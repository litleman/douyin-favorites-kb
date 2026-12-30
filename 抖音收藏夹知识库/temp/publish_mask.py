#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""发布树脱敏规则（唯一实现）。

两个脚本共用本模块：
  - build_publish.py   拷贝进发布树时把敏感形态遮掉
  - check_publish_leaks.py  推送前扫描发布树，命中即退出码 2

规则是「形态规则」，不写死具体条目；新增规则只在这里加，两边同时生效。

被遮的六类：
  1. 别人机器上的磁盘路径（OCR 会把 "C:\\Users\\<用户名>" 咬成很多变体）
  2. 邮箱 / 手机号
  3. API 令牌 / Bearer 头
  4. 他人靶机内网地址（回环地址不算，那是本机）
  5. 演示口令（英文关键词、中文关键词、账号/密码配对、JSON 字段）
  6. 本机绝对路径
"""
from __future__ import annotations

import re

# 引号用 chr 拼，避免正则里的引号把 Python 字符串弄乱
_QS = chr(34) + chr(39)
_TAIL_CLS = r"[^\s，。；：、" + _QS + r"<>（）()\[\]]*"
_USER_CLS = r"[A-Za-z][^\s，。；：、" + _QS + r"<>（）()\[\]]+"

# ---------- 1. Windows 用户目录路径 ----------
# OCR 退化形态：`C:\Users\gugu\` `C：\Users\gugu\` `C\Usersigugu\`
#               `CVUsersgugu\` `：\users\gugu\` `C:\User$\gug\`
# 只认「盘符/冒号/斜杠」这些路径上下文；裸的 users（数据库表名、英文散文）不认。
# 用户名段至少 2 字符，避免吃掉 "ACTIVE USERS" 这种独立单词。
RE_USERPATH = re.compile(
    r"(?<![A-Za-z0-9_])"
    + r"(?:"
    + r"[a-zA-Z][:：]?[\\/]?[vV]?[uU]sers(?:[\\/]" + _TAIL_CLS + r"|" + _USER_CLS + r")"
    + r"|[:：][\\/]?[uU]sers[\\/]" + _TAIL_CLS
    + r"|[\\/][uU]sers[\\/]" + _TAIL_CLS
    + r")"
)

# ---------- 2. 邮箱 / 手机号 ----------
RE_EMAIL = re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
RE_PHONE = re.compile(r"(?<![0-9A-Za-z])1[3-9]\d{9}(?![0-9A-Za-z])")

# ---------- 3. 令牌 ----------
RE_KEY = re.compile(r"sk-[A-Za-z0-9]{16,}")
RE_BEARER = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9_\-\.=]{16,}")

# ---------- 4. 内网地址 ----------
# 候选：数字段用 . , ， · 分隔（OCR 常把点咬成逗号），随后按 octet ≤255 + 私网段判定。
# 不用单一正则的原因是 "10.0.19045"（Windows 版本号）与 "192.168.126.2."（句尾点）会误伤。
RE_IP_CAND = re.compile(r"\d{1,3}(?:[.,，·]\d{1,3}){2,3}(?!\d)")


def _is_private_ip(parts: list[int]) -> bool:
    if len(parts) not in (3, 4):
        return False
    if any(p > 255 for p in parts):
        return False
    a, b = parts[0], parts[1]
    if a == 192 and b == 168:
        return True
    if a == 10:
        return True
    if a == 172 and 16 <= b <= 31:
        return True
    return False


def mask_privip(text: str) -> str:
    def repl(m: re.Match) -> str:
        raw = m.group(0)
        parts = [int(x) for x in re.split(r"[.,，·]", raw)]
        if _is_private_ip(parts):
            return "<内网地址，已脱敏>"
        return raw

    return RE_IP_CAND.sub(repl, text)


# ---------- 5. 演示口令 ----------
# 英文关键词必须带分隔符，避免误伤 "username/password/phone" 这种字段名列举。
RE_SECRET = re.compile(
    r"(?i)\b(password|passwd|pwd)(\s*[:=：&]\s*)(\"|')?[A-Za-z0-9_\-./]{3,}"
)
# 中文关键词：带分隔符，或本身就是弱默认口令（含 OCR 变形：ka1i / kall / kal）。
RE_SECRET_CN = re.compile(r"(密码|口令)(\s*[:=：]\s*|\s*/\s*)?([A-Za-z0-9_\-./]{3,})")
# 账号/密码成对出现（视频里演示登录框最常见的形态）
RE_CRED_PAIR = re.compile(
    r"(?i)(账号|用户|user|account)(\s*[:：]?\s*)([A-Za-z0-9_]{2,})\s*[/／]\s*"
    r"(密码|口令|password|passwd|pwd)(\s*[:：]?\s*)([A-Za-z0-9_]{2,})"
)
# 裸的「账号/口令」对（演示登录成功后的输出：kali/kali、root/toor）
RE_BARE_PAIR = re.compile(
    r"(?<![A-Za-z0-9_])([A-Za-z0-9_]{2,12})\s*[/／]\s*([A-Za-z0-9_]{2,12})(?![A-Za-z0-9_])"
)
# JSON 形态："password": "xxx" —— 保住 JSON 结构，只换值
RE_JSON_SECRET = re.compile(
    r"(?i)(\"?\b(?:password|passwd|pwd|token|secret|api[_-]?key|access[_-]?key)\b\"?"
    r"\s*:\s*\")([^\"]{3,})(\")"
)
WEAK_DEFAULTS = {
    "kali", "ka1i", "kall", "kal", "kal1", "ka11", "kail",
    "root", "toor", "admin", "admin123", "admin1234",
    "123456", "12345678", "pass", "password", "passwd",
    "qwerty", "qwe123", "test", "guest",
}


def mask_secrets(text: str) -> str:
    text = RE_JSON_SECRET.sub(lambda m: f"{m.group(1)}<口令，已脱敏>{m.group(3)}", text)
    text = RE_SECRET.sub(lambda m: f"{m.group(1)}{m.group(2)}<口令，已脱敏>", text)
    text = RE_CRED_PAIR.sub(
        lambda m: f"{m.group(1)}{m.group(2)}{m.group(3)}/{m.group(4)}{m.group(5)}<口令，已脱敏>",
        text,
    )

    def bare_sub(m: re.Match) -> str:
        a, b = m.group(1).lower(), m.group(2).lower()
        # 两边都是已知的弱默认口令（kali/kali、root/toor）才遮；
        # 只遮一边会误伤 2026/12、01/02 这类日期。
        if a in WEAK_DEFAULTS and b in WEAK_DEFAULTS:
            return f"{m.group(1)}/<口令，已脱敏>"
        return m.group(0)

    text = RE_BARE_PAIR.sub(bare_sub, text)

    def cn_sub(m: re.Match) -> str:
        sep = m.group(2) or ""
        token = m.group(3)
        if sep.strip() or token.lower() in WEAK_DEFAULTS:
            return f"{m.group(1)}{sep}<口令，已脱敏>"
        return m.group(0)

    return RE_SECRET_CN.sub(cn_sub, text)


# ---------- 6. 本机绝对路径 ----------
RE_LOCALPATH = re.compile(r"(?<![A-Za-z0-9])([A-Za-z]:\\Users\\|D:\\Administrator\\|D:\\Python\d)")


def mask_localpath(text: str) -> str:
    return RE_LOCALPATH.sub("<本机路径，已脱敏>", text)


# ---------- 其它 ----------
def mask_emails(text: str) -> str:
    return RE_EMAIL.sub("<视频画面里的邮箱，已脱敏>", text)


def mask_phones(text: str) -> str:
    return RE_PHONE.sub("<视频画面里的手机号，已脱敏>", text)


def mask_keys(text: str) -> str:
    text = RE_KEY.sub("sk-********（视频画面里的 API 令牌，已脱敏）", text)
    return RE_BEARER.sub("Bearer <令牌，已脱敏>", text)


def mask_userpaths(text: str) -> str:
    return RE_USERPATH.sub("<用户目录路径，已脱敏>", text)


# ---------- 顺序敏感：先遮长的形态，再遮短的 ----------
def mask_text(text: str) -> str:
    text = mask_userpaths(text)
    text = mask_localpath(text)
    text = mask_keys(text)
    text = mask_emails(text)
    text = mask_phones(text)
    text = mask_privip(text)
    text = mask_secrets(text)
    return text


# ---------- 扫描用：返回 [(规则名, 样本)] ----------
def scan_text(text: str) -> list[tuple[str, str]]:
    hits: list[tuple[str, str]] = []
    for m in RE_USERPATH.finditer(text):
        hits.append(("USERPATH", m.group(0)[:80]))
    for m in RE_LOCALPATH.finditer(text):
        hits.append(("LOCALPATH", m.group(0)[:80]))
    for m in RE_EMAIL.finditer(text):
        hits.append(("EMAIL", m.group(0)[:80]))
    for m in RE_PHONE.finditer(text):
        hits.append(("PHONE", m.group(0)[:80]))
    for m in RE_KEY.finditer(text):
        hits.append(("KEY", m.group(0)[:40]))
    for m in RE_BEARER.finditer(text):
        hits.append(("BEARER", m.group(0)[:40]))
    for m in RE_IP_CAND.finditer(text):
        parts = [int(x) for x in re.split(r"[.,，·]", m.group(0))]
        if _is_private_ip(parts):
            hits.append(("PRIVIP", m.group(0)[:40]))
    for m in RE_JSON_SECRET.finditer(text):
        hits.append(("SECRET-JSON", m.group(0)[:60]))
    for m in RE_SECRET.finditer(text):
        hits.append(("SECRET", m.group(0)[:60]))
    for m in RE_CRED_PAIR.finditer(text):
        hits.append(("SECRET-PAIR", m.group(0)[:60]))
    for m in RE_BARE_PAIR.finditer(text):
        if m.group(1).lower() in WEAK_DEFAULTS and m.group(2).lower() in WEAK_DEFAULTS:
            hits.append(("SECRET-BARE", m.group(0)[:60]))
    for m in RE_SECRET_CN.finditer(text):
        sep = (m.group(2) or "").strip()
        if sep or m.group(3).lower() in WEAK_DEFAULTS:
            hits.append(("SECRET-CN", m.group(0)[:60]))
    return hits
