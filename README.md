# cf-linglu · 灵鹿优选数据仓库

自动采集、测速、更新的 Cloudflare 优选 IP / 优选域名列表，以及公开节点订阅聚合。所有数据由 GitHub Actions 定时运行脚本生成并提交到本仓库，不需要手动维护。

数据文件可直接通过 GitHub Pages 自定义域名访问（见 `CNAME`），格式为 `https://cf.80.l.cd/<文件名>`，例如：

- `https://cf.80.l.cd/vps789.txt`
- `https://cf.80.l.cd/fastest100.txt`
- `https://cf.80.l.cd/output/All_Configs_base64_Sub.txt`

也可以用 GitHub 原始链接：`https://raw.githubusercontent.com/yanghanhanyingshi/cf-linglu/main/<文件名>`。

> 文中条数均为 2026-12-11 核查时的数值，每轮运行都会浮动，以文件实际内容为准。数据最后更新时间看仓库的提交记录。

---

## 快速使用

### 优选 IP / 域名列表（*.txt）

每行一条，格式为 `地址:端口#备注`，例如：

```
104.16.43.26:443#US-☆灵鹿优选☆
cfsaas.080112.xyz:443#☆灵鹿优选☆
```

用法示例：

- **edgetunnel 后台**：「优选订阅生成 → 自定义优选」里粘贴列表文件的 URL（推荐用上面的 Pages 地址），或直接把需要的行粘贴进去。
- **客户端订阅聚合**：把文件 URL 填到支持聚合订阅的工具里。
- **手动挑节点**：优先用带测速排序的文件（`fastest100.txt`、`vps789-50.txt`、`linglu-03.txt`），越靠前延迟越低（机房视角，见文末注意事项）。

### 节点订阅（output/ 目录）

- 通用订阅（Base64）：把 `https://cf.80.l.cd/output/All_Configs_base64_Sub.txt` 填到 v2rayN、Clash 等客户端的订阅地址里即可。
- 明文版：`output/All_Configs_Sub.txt`（一行一个节点链接，含订阅信息头）。
- 分片版：`output/Sub1.txt` ~ `Sub19.txt`（每片 500 行），对应的 Base64 版在 `output/Base64/Sub<N>_base64.txt`。节点太多时可用分片订阅。

订阅内容来自公开源聚合（见 `linglu_sub.py`），可用性不保证，失效节点刷新订阅后会自动轮换。

---

## 数据文件一览

### 优选域名（vps789.py 生成，每小时更新）

数据源：[vps789.com](https://vps789.com/cfip/) 的 CF 优选 CNAME 域名表。脚本用浏览器逐页抓全后逐个 HTTPS 测速，按延迟从低到高排序。

| 文件 | 内容 | 格式 | 参考条数 |
| --- | --- | --- | --- |
| `vps789.txt` | 全部优选域名（未测速排序，抓取顺序） | `域名:443#☆灵鹿优选☆` | 649 |
| `vps789-50.txt` | 测速最快的 50 个域名 | 同上 | 50 |
| `vps789-100.txt` | 测速最快的 100 个域名 | 同上 | 100 |

### 优选 IP · 大批量（main.py 生成，每 12 小时更新）

数据源：`zip.cm.edu.kg/all.txt`、`bestcf.pages.dev`（WARP IP）、`countrymerge.pages.dev/all.txt` 三个公开列表。合并去重后逐个 HTTP 测速，只保留可达的，按延迟排序。备注里的两位字母是国家代码，`XX` 表示未识别。

| 文件 | 内容 | 格式 | 参考条数 |
| --- | --- | --- | --- |
| `all.txt` | 全部测速可达的 IP（已按延迟排序） | `IP:端口#国家-☆灵鹿优选☆` | 13089 |
| `fastest100.txt` | 延迟最低的 100 个 | 同上 | 100 |
| `fastest300.txt` | 延迟最低的 300 个 | 同上 | 300 |

### 优选 IP · 灵鹿精选（linglu.py 生成，每 3 小时更新）

数据源：17 个公开 CF 优选 IP 源（090227、wetest、vps789 接口、IPDB 等，完整列表见脚本内 `CONFIG["ip_sources"]`）。流程：多源采集 → 去重 → 端口可用性筛选（443/2052/2053/2082/2083/2086/2087/2095/2096/8443/8444）→ 查询 IP 所属国家/地区 → TCP 延迟深度检测。地区查询结果缓存在 `Cache.json`，避免重复请求。

| 文件 | 内容 | 格式 | 参考条数 |
| --- | --- | --- | --- |
| `linglu-01.txt` | 基础筛选可用的 IP（带国家） | `IP:443#国家-☆灵鹿优选☆` | 122 |
| `linglu-02.txt` | TCP 深度检测后仍可用的 IP（带国家） | 同上 | 122 |
| `linglu-03.txt` | 同 `linglu-02`，按延迟排序，行尾带延迟标注 | `IP:443#国家-☆灵鹿优选☆ (延迟: Xms)` | 122 |
| `linglu-04.txt` | 基础筛选可用的 IP（纯 IP） | 每行一个 IP | 122 |
| `linglu-05.txt` | TCP 深度检测后仍可用的 IP（纯 IP） | 每行一个 IP | 122 |
| `Cache.json` | IP 地区缓存：`{ "IP": {"region": "国家代码", "timestamp": "..."} }`，脚本自动读写，不要手动改 | JSON | 848 条缓存 |

注意：`linglu-03.txt` 行尾有 ` (延迟: Xms)` 标注，适合人工挑节点；直接导入优选列表前请去掉尾巴，或改用 `linglu-02.txt`。

### 优选 IP · 麒麟（qilin.py 生成，每 6 小时更新）

数据源：`api.uouin.com/cloudflare.html`。脚本用浏览器打开页面后用正则提取全部 IP、校验、去重、排序。**不做测速**，顺序为 IP 字典序。

| 文件 | 内容 | 格式 | 参考条数 |
| --- | --- | --- | --- |
| `qilin_ip.txt` | 页面提取的优选 IP | `IP:443#☆灵鹿优选☆` | 40 |

### 节点订阅（linglu_sub.py 生成，每 8 小时更新）

数据源：13 个公开订阅源（6 个 Base64 订阅 + 7 个明文列表，完整列表见脚本内 `links` / `dir_links`）。合并后按协议过滤（vmess / vless / trojan / ss / ssr / hy2 / tuic / warp）并去重。

| 文件 | 内容 |
| --- | --- |
| `output/All_Configs_Sub.txt` | 全部节点明文版（一行一个节点链接，文件头含订阅标题/流量信息） |
| `output/All_Configs_base64_Sub.txt` | 上面文件的 Base64 版，通用订阅地址用这个 |
| `output/Sub1.txt` ~ `Sub19.txt` | 明文分片，每片 500 行（片数随节点总数浮动） |
| `output/Base64/Sub<N>_base64.txt` | 对应分片的 Base64 版 |

---

## 脚本说明

| 脚本 | 做什么 | 输入（数据源） | 输出 | 依赖 |
| --- | --- | --- | --- | --- |
| `vps789.py` | 浏览器逐页抓取优选 CNAME 域名表，HTTPS 测速排序；抓取异常时不覆盖旧文件 | vps789.com/cfip | `vps789.txt`、`vps789-50.txt`、`vps789-100.txt` | playwright、requests |
| `main.py` | 下载 3 个 IP 列表，提取 IP/端口/国家，HTTP 测速排序 | zip.cm.edu.kg、bestcf.pages.dev、countrymerge.pages.dev | `all.txt`、`fastest100.txt`、`fastest300.txt` | requests |
| `linglu.py` | 17 源采集 IP，端口筛选 + 地区识别 + TCP 延迟检测，地区结果走 `Cache.json` 缓存 | 见脚本 `CONFIG["ip_sources"]` | `linglu-01.txt` ~ `linglu-05.txt`、`Cache.json`、日志 `linglu.log` | requests、urllib3 |
| `qilin.py` | 浏览器打开页面，正则提取 IP 去重排序（不测速） | api.uouin.com/cloudflare.html | `qilin_ip.txt` | playwright |
| `linglu_sub.py` | 拉取 13 个公开订阅源，解码、按协议过滤、去重、合并并分片 | 见脚本 `links` / `dir_links` | `output/` 全部订阅文件 | requests、pybase64 |

`requirements.txt` 目前只有 `requests`；各工作流运行时会按需自行安装各自依赖（playwright、pybase64 等），本地运行请按上表补装。

---

## 自动化工作流（.github/workflows/）

所有工作流都在 GitHub Actions 上定时运行，生成的数据自动提交回 `main` 分支。也可以在仓库 Actions 页手动点 Run workflow 立即跑一次。

| 工作流文件 | 名称 | 触发 | 运行脚本 | 提交的文件 |
| --- | --- | --- | --- | --- |
| `vps789.yml` | vps789 | 每小时 07 分；改 `vps789.py` 或该工作流文件时；手动 | `vps789.py` | `vps789.txt`、`vps789-50.txt`、`vps789-100.txt` |
| `linglu.yml` | 灵鹿IP | 每 3 小时的 17 分；手动 | `linglu.py` | `linglu-01.txt` ~ `linglu-05.txt`、`Cache.json` |
| `linglu_sub.yml` | 节点采集 | 每 8 小时的 27 分；push 到 main；手动 | `linglu_sub.py` | `output/` |
| `update.yml` | 上万IP | 每 12 小时的 37 分；手动 | `main.py` | `all.txt`、`fastest100.txt`、`fastest300.txt` |
| `麒麟优选-ip.yml` | 麒麟优选-ip | 每 6 小时的 47 分；手动 | `qilin.py` | `qilin_ip.txt` |

定时已错开整点（07/17/27/37/47 分），避免 GitHub 调度高峰把任务丢弃。注意：`linglu_sub.yml` 提交时用的是强制推送（`git push --force`），改这个工作流时要小心，不要覆盖其它工作流刚提交的数据。

`CNAME` 是 GitHub Pages 的自定义域名配置（`cf.80.l.cd`），删掉后 Pages 地址会失效。

---

## 本地运行

环境：Python 3.11 或 3.12。

```bash
# 基础依赖（main.py / linglu.py）
pip install requests urllib3

# vps789.py / qilin.py 还需要浏览器
pip install playwright
playwright install chromium

# linglu_sub.py 还需要
pip install pybase64

# 运行（在仓库根目录执行，输出文件写到当前目录）
python vps789.py      # 生成 vps789*.txt
python main.py        # 生成 all.txt / fastest100.txt / fastest300.txt
python linglu.py      # 生成 linglu-01.txt ~ linglu-05.txt，日志在 linglu.log
python qilin.py       # 生成 qilin_ip.txt
python linglu_sub.py  # 生成 output/ 订阅文件
```

本地运行会覆盖仓库里的同名数据文件，提交前注意别把本地测速结果和云端结果混在一起。

---

## 格式约定

- 带国家：`IP:端口#国家代码-☆灵鹿优选☆`，国家代码为两位字母（如 `US`、`KR`），`XX` 表示未识别。
- 不带国家：`地址:443#☆灵鹿优选☆`（域名或 IP 均可）。
- 纯 IP 文件（`linglu-04.txt`、`linglu-05.txt`）：每行一个 IP，无端口无备注。
- 订阅文件：一行一个节点链接（vmess://、vless:// 等）；Base64 版为整文件编码后的单行文本。

---

## 注意事项

- **延迟是机房视角**：测速在 GitHub Actions 机房进行，排序只作参考；你本地网络下的实际延迟可能完全不同，重要节点建议本地再测一遍。
- **数据会自动轮换**：优选 IP 和公开节点随时上下线，列表每轮都会变，不要把某个 IP 当长期固定地址。
- **定时任务保活**：GitHub 规定仓库连续 60 天无提交会停用定时工作流；本仓库数据提交频繁，正常不会触发，若发现数据停更先看 Actions 页工作流是否被禁用。
- **工作流改动需网页操作**：通过 API 修改 `.github/workflows/` 下文件需要额外的 workflows 权限，接口写入会被拒；改工作流请在 GitHub 网页编辑器里操作。
- 本仓库数据来自公开源自动聚合，仅供学习与自用，请遵守各数据源站点的使用条款。
