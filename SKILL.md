---
name: medical-device-standards
version: 1.1.0
description: "Use when 建医械标准目录索引、检查更新并生成离线检索网页。"
author: 医械研发
license: MIT
platforms: [windows, linux, macos]
---

# 医械标准库

## 用途与范围

生成单文件离线检索网页，提供 NMPA、FDA 市场切换；CE 暂无数据。
NMPA 覆盖国家标准、行业标准、征求意见稿和通用支撑标准，不含企业标准；不承诺团体标准全量收录。
页面支持标准号、名称、适用范围、中英文词及已收录俗称检索，提供筛选、收藏、最近查看和官方页面跳转。
收藏和最近查看保存在使用者自己的浏览器，不随技能文件分发。
本工具是目录索引，不提供标准正文副本。官方页面是否能查看正文取决于对应标准的公开情况。

## 运行条件

Python 3.8 或以上，仅使用标准库。首次更新需要联网；已生成的网页可离线检索。
不包含任何预设代理地址或账号。网络访问遵循使用者环境配置；请勿把个人连接信息提交到公共仓库。

## 操作

在技能目录执行：

```text
python run.py --market all
python run.py --market nmpa
python run.py --market fda
python run.py --build
python run.py --open
python run.py --only catalog
python run.py --only history
python run.py --only drafts
python run.py --only detail
python run.py --only support
```

Windows 可双击 `启动.bat`。默认更新 NMPA 和 FDA。
首次完整初始化请使用 `--market all`。单市场更新和单源更新用于已有完整数据的目录；只抓某一市场不保证满足整库发布条件。
正式更新只使用 `run.py`，不要直接运行抓取子脚本改正式数据。

```text
python scripts/check_updates.py --market nmpa
python scripts/check_updates.py --market fda
python scripts/check_updates.py --market all
python -B scripts/test_stability.py
```

更新检查可能在没有数据或发现更新时触发正式更新。NMPA 快速检查仅核对草案通知，不能据此断言所有新发布标准均无变化。
检查退出码：0 为未发现新增，1 为发现更新，2 为检查失败。正式更新退出码 0 才表示成功。

## 数据与安全

- 更新保存到新的 `data/runs/` 批次；全部步骤和质量检查通过后才启用。
- 失败批次不替换当前数据，已有页面保留；同名新页面另存，不覆盖旧页面。
- 仅当新版官方详情明确列出旧版标准号、旧版当前为现行、新版为即将实施且实施日期未到时，安全更新流程会在暂存批次中保留新旧两条和旧版详情；不降低旧记录消失门禁。匹配不唯一、实施日期已到或状态不符时不自动保留，仍按异常拦截；实施日后也不会自动删除旧版，须按官方状态复核。
- `references/fda_enrichment.json` 为按记录链接对应的增强资料，只含关联链接、中文说明及必要详情字段；不是完整运行数据。
- `references/zh2en_seed.json` 为中英文检索词种子。首次使用会建立使用者自己的运行数据。
- 增强资料并非自动翻译服务。新条目资料不足时会被拦截，需维护者审核更新后重试；不得编造说明或降低检查标准。
- 不含运行缓存、已生成网页、原始响应、个人收藏、浏览记录、账号、密码、密钥或预设代理连接。

## 输出与异常

输出文件为技能目录下 `医械标准库_<数据日期>.html`，同名时附加生成时间。
当前数据以最新成功批次为准，不应把初始 `data/*.json` 当作当前数据。
更新失败时报告具体步骤、原因及未启用批次；不能把失败报成“无更新”或“已成功”。
标准状态、适用性和内容以官方发布为准，中文说明仅供检索参考。
