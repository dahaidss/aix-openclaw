# TOOLS.md - Local Notes

Skills define _how_ tools work. This file is for _your_ specifics — the stuff that's unique to your setup.

## What Goes Here

Things like:

- Camera names and locations
- SSH hosts and aliases
- Preferred voices for TTS
- Speaker/room names
- Device nicknames
- Anything environment-specific

### finance (skill)

- 位置: `~/.openclaw/workspace/skills/finance/`
- 功能: LOF基金溢价率计算、白银期货数据查询
- 期货代码: AG2606.SHF (沪银2606)
- 昨日结算字段: pre_settle (不是 pre_close!)
- 用法:
  ```bash
  python3 ~/.openclaw/workspace/skills/finance/scripts/lof_premium_final.py [日期]
  ```
- 示例: 计算今天溢价率
  ```bash
  python3 ~/.openclaw/workspace/skills/finance/scripts/lof_premium_final.py
  ```

## Examples

```markdown
### Cameras

- living-room → Main area, 180° wide angle
- front-door → Entrance, motion-triggered

### SSH

- home-server → 192.168.1.100, user: admin

### TTS

- Preferred voice: "Nova" (warm, slightly British)
- Default speaker: Kitchen HomePod
```

## Why Separate?

Skills are shared. Your setup is yours. Keeping them apart means you can update skills without losing your notes, and share skills without leaking your infrastructure.

---

Add whatever helps you do your job. This is your cheat sheet.
