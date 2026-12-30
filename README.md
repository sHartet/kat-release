# KAT 发布仓库

本目录是 KAT（HikariCluster）的公开更新与在线主题清单源。

## 目录约定

| 本地目录 | 用途 | 是否上传 Gitee |
|---|---|---|
| `Release/` | 最新 KAT 安装包、`update.json`、发布说明 | 清单/说明是；APK 走 Releases 附件 |
| `Release/theme/` | 已审核的「内置在线主题」`.kat-theme.zip`、`index.json`、`previews/` | 是 |
| `Release/custom theme/` | 已审核的「用户自制在线主题」`.kat-theme.zip`、`index.json`、`previews/` | 是 |
| `theme - 待审核/` | 我自制的、尚未审核的内置在线主题；仅本地 | 否（.gitignore） |
| `custom theme - 待审核/` | 用户投稿、尚未审核的主题；仅本地 | 否（.gitignore） |
| `主题素材/` | 制作素材，仅本地 | 否（.gitignore） |

只有审核通过的主题才复制到 `Release/theme/` 或 `Release/custom theme/`；待审核目录绝不推送 Gitee。

## 清单

- `Release/update.json`：最新 APK 的 `versionCode`、`versionName`、`file`、`tag`、`url`、`size`、`sha256`、`notes`。
- `Release/theme/index.json` 与 `Release/custom theme/index.json`：
  `kat-theme-index/1`，`themes[]` 带 `id / name / author / file / size / sha256 / preview`；大 zip 另带 `url` 指向 Releases 附件。
- 主题包必须通过当前 `kat-theme-maker` 的严格校验（`theme.json` + `delivery.json` + 完整交接文件），否则不写入清单。

## 大文件：Gitee Releases 附件

Gitee 对匿名 raw 下载大文件会返回 `large file require login for access`（实测 26MB APK 如此），所以：

- 仓库里只提交小型 JSON 清单和索引；APK 与主题 zip 保留在本地对应目录，但由 `.gitignore` 排除，**不提交 Git**。
- 发布新 APK：在 Gitee `发行版` 创建 tag `v<versionName>`，上传 `HikariCluster-<versionName>-generic.apk`；`kat_release_tool.py update` 会把 `url` 写成 `.../releases/download/<tag>/<file>`。
- 发布在线主题：把审核通过的 zip 上传到 Gitee Releases（同一发行版或专用 tag），在对应目录的 `asset_urls.json` 写 `{ "文件名.zip": "完整下载URL" }`，再跑 `kat_release_tool.py theme|custom`，索引条目就会带 `url`。
- 新版本从 `Release/` 移除旧 APK 不再提交；旧附件如需清理在 Gitee 发行版里删除。

## 维护工具

`tools/kat_release_tool.py`（本机需有 kat-theme-maker 的校验脚本）：

```powershell
python tools/kat_release_tool.py theme    # 重建内置在线主题清单 + previews
python tools/kat_release_tool.py custom   # 重建用户自制在线清单 + previews
python tools/kat_release_tool.py update   # 扫描 Release/HikariCluster-*.apk 写 update.json
python tools/kat_release_tool.py all
```

更新 APK 前先把旧 APK 从 `Release/` 移除，再放入新 APK并上传到 Gitee Releases；`release-notes.txt` 会被写进 `update.json.notes`。

## 客户端

KAT 的「设置 → 升级 → 检查更新」读取 `Release/update.json`，下载并校验后交现有系统安装确认。
主题页分为「本地 / 在线」：在线读取上表的 `index.json`，下载并校验后加入本机本地列表。

## GitHub 镜像下载源（0.5.188+）

- 公开镜像仓库：<https://github.com/sHartet/kat-release>，`master` 分支的清单与预览和本 Gitee 仓库一致；大文件放在同名 GitHub Release tag 的附件里。
- KAT 客户端「设置 → 升级」内可切下载源：**Gitee（默认）/ GitHub**。该选择同时作用于软件更新、内置在线主题、用户自制在线主题和兑换入口。
- 客户端在 GitHub 源下用 GitHub Contents API 读取清单/预览（raw.githubusercontent.com 在部分网络不可达），并把索引里的 Gitee Releases 链接映射为 GitHub 同名 Release 下载链接。
- 发布新软件/主题时，除 Gitee 外还需把同一提交 push 到 GitHub `master`，并把对应 APK/主题附件上传到 GitHub 同名 tag 的 Release。

