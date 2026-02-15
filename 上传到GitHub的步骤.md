# 把政策监控脚本放到 GitHub 并每天 9 点自动运行 —— 傻瓜式步骤

下面按顺序做就行，不用懂技术，照着点、照着输入即可。

---

## 第一步：注册 GitHub 账号（准备）

1. 打开浏览器，地址栏输入：**https://github.com**，回车。
2. 页面右上角点 **“Sign up”**（注册）。
3. 按提示填写：
   - 邮箱（用你常用的，要能收验证邮件）
   - 密码（自己设一个，记牢）
   - 用户名（会变成你的主页地址，比如 `yoki` 就是 `github.com/yoki`）
4. 验证你是真人（按网页提示完成）。
5. 到邮箱里点 GitHub 发的验证链接，完成注册。
6. 登录后，你就有一个 GitHub 账号了，先不用管别的，继续下一步。

---

## 第二步：项目里已经帮你写好的东西（不用你写）

你的 Cursor 项目里已经放好了这些，**你不用自己新建**，只要知道有就行：

- **`.github/workflows/daily-policy.yml`**  
  这是“每天北京时间早上 9 点跑一次脚本”的配置。  
  GitHub 服务器用的是 UTC 时间，北京时间 9 点 = UTC 凌晨 1 点，所以里面写的是 `cron: '0 1 * * *'`，你不用改。

- **`requirements.txt`**  
  里面写了脚本需要的两个库（requests、beautifulsoup4），上传到 GitHub 后，自动跑的时候会按这个装依赖。

- **`monitor_gov.py`** 已改过  
  飞书 Webhook 会优先从“环境变量”里读，这样你可以把真实链接放在 GitHub 的 Secrets 里，代码里不会泄露。

你只要按下面第三步把**整个项目文件夹**上传到 GitHub 即可（包括 `.github`、`monitor_gov.py`、`requirements.txt` 等）。

---

## 第三步：把代码从 Cursor 上传到 GitHub（上传）

有两种常用方式，任选其一即可。

### 方式 A：用 Cursor 自带的“源代码管理”上传（推荐，全程在 Cursor 里）

1. **在 Cursor 里初始化 Git（只需做一次）**
   - 左侧点 **“源代码管理”** 图标（像分叉的那一个），或按 `Ctrl+Shift+G`。
   - 若提示“未检测到 Git 仓库”，点 **“初始化存储库”**；若已经显示有更改文件，说明已经初始化过，跳到第 2 步。

2. **把当前文件都“暂存”**
   - 在“源代码管理”面板里，在“更改”下面会看到一列文件（如 `monitor_gov.py`、`.github/workflows/daily-policy.yml`、`requirements.txt` 等）。
   - 在每个文件右边点 **“+”**，或在上方 **“更改”** 旁边点 **“+”**，把所有更改都加进暂存区。

3. **第一次提交**
   - 在上方输入框里输入说明，比如：**上传政策监控脚本**。
   - 点 **“提交”** 按钮（或 `Ctrl+Enter`）。

4. **在 GitHub 上新建一个仓库（空仓库）**
   - 浏览器打开 **https://github.com/new**（已登录状态下）。
   - **Repository name** 随便起一个，比如：**policy-bot**。
   - 选 **Public**，下面 **不要** 勾选 “Add a README file” 等（保持空仓库）。
   - 点 **“Create repository”**。

5. **把本地仓库和 GitHub 连起来并推送**
   - 回到 Cursor，“源代码管理”里点 **“...”**（更多操作）→ 选 **“推送”**，或先选 **“添加远程存储库”**。
   - 若是**添加远程**：  
     - 名称填：**origin**  
     - URL 填：`https://github.com/你的用户名/你的仓库名.git`  
     例如：`https://github.com/yoki/policy-bot.git`  
     填完后确定。
   - 再点 **“...”** → **“推送”**；若提示选择分支，选 **main**（没有就选 **master**），并选择“发布分支”或“推送当前分支”。
   - 若弹出登录：在浏览器里用你的 GitHub 账号登录授权即可。完成后，代码就在 GitHub 上了。

6. **确认是否成功**
   - 浏览器打开：`https://github.com/你的用户名/你的仓库名`，能看到 `monitor_gov.py`、`.github`、`requirements.txt` 等，就说明上传成功。

### 方式 B：用 GitHub 网页上传（不想用 Git 时）

1. 浏览器打开 **https://github.com** 并登录。
2. 右上角 **“+”** → **“New repository”**。
3. 仓库名填 **policy-bot**（或任意），Public，不勾选 README，点 **Create repository**。
4. 进入新建的仓库后，点 **“uploading an existing file”** 或 **“Add file” → “Upload files”**。
5. 从你电脑里打开 **`d:\policy bot`** 文件夹，把下面这些**拖进**网页上传区（不要漏）：
   - `monitor_gov.py`
   - `requirements.txt`
   - 整个 **`.github`** 文件夹（里面有 `workflows`，再里面有 `daily-policy.yml`）
6. 下面 **Commit message** 填：上传政策监控脚本，点 **Commit changes**。
7. 传完后，仓库里能看到这些文件和 `.github/workflows/daily-policy.yml` 就对了。

---

## 第四步：保护飞书 Webhook（隐私 + 设置 Secrets）

你的飞书 Webhook 链接**不能写在代码里再传到网上**，否则别人能看到。所以用 GitHub 的 **Secrets** 存起来，脚本在云端跑时会从环境变量里读，不会出现在代码里。

1. 打开你的仓库页面：**https://github.com/你的用户名/你的仓库名**。
2. 点顶部的 **“Settings”**（设置）。
3. 左侧菜单里找到 **“Secrets and variables” → “Actions”**，点进去。
4. 点 **“New repository secret”**。
5. **Name** 填：**FEISHU_WEBHOOK_URL**（必须和这个一模一样，不能多空格）。
6. **Secret** 里粘贴你的**完整飞书 Webhook 地址**（就是原来写在 `monitor_gov.py` 里的那一整串，以 `https://open.feishu.cn/open-apis/bot/v2/hook/...` 开头）。
7. 点 **“Add secret”**。
8. 保存后，只有 GitHub 在跑脚本时能用到这个值，别人看不到，代码里也不会出现。

**本地自己运行脚本时**可以二选一：
- 在 `monitor_gov.py` 里把 `_get_webhook_url()` 里那行默认地址中的 **“你的webhook编号”** 改成你的真实 Webhook 编号；  
  或  
- 在本地设置环境变量 **FEISHU_WEBHOOK_URL** 为你飞书 Webhook 的完整地址（高级用户可用）。

---

## 之后怎么用

- **自动运行**：不用你做任何事，GitHub 会每天在北京时间早上 9 点自动跑一次 `monitor_gov.py`，有新政会推到你飞书。
- **手动跑一次**：打开仓库 → 点顶部 **“Actions”** → 左边选 **“每日政策监控”** → 右边 **“Run workflow”** → 再点一次 **“Run workflow”**，等一会儿就能跑完。
- **看有没有报错**：在 **Actions** 里点某次运行，看里面的步骤是否都是绿色勾；若有红叉，点进去看日志排查（常见是没设 **FEISHU_WEBHOOK_URL** 或填错）。

按上面四步做完，你就实现了：**代码在 GitHub，每天 9 点云端自动跑，飞书 Webhook 用 Secrets 保护，电脑关机也不影响。**

如有某一步的界面和我说的不完全一样（GitHub 会改版），可以记住“最终目标”：  
- 第一步：有 GitHub 账号；  
- 第二步：项目里已有 workflow 和 requirements；  
- 第三步：整个项目（含 `.github`）上传到 GitHub；  
- 第四步：在仓库 Settings → Secrets and variables → Actions 里添加 **FEISHU_WEBHOOK_URL**。
