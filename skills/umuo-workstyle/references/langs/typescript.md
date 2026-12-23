# 前端 / TypeScript 开发与架构规范

写或修改 TypeScript、JavaScript、React/Vue 等前端代码时遵循本文件。涉及视觉体验、移动适配与导出时，同时读取 [ui-and-export.md](../ui-and-export.md)。

## 1. 工程初始化与架构思维（拒绝“拉成一坨”）

- **包管理器优先 `pnpm` 或 `bun`**：新项目优先使用 **`pnpm`** 或 **`bun`** 初始化和管理依赖；已有项目沿用现有的包管理器与 lockfile，不擅自切换。
- **先用成熟方案，不重复手搓轮子**：表单校验、请求状态管理、复杂表格/图表、富文本等通用能力，先检索并评估现有成熟开源库与组件，再决定是否封装或自研。
- **按业务特性（feature）或清晰职责分层**（避免把 API 请求、数据转换、复杂业务规则、全局状态和几百行 JSX/模板全塞进一个巨型页面组件）：
  ```text
  src/
  ├── features/<domain>/
  │   ├── components/     # 纯展示或轻交互 UI 组件
  │   ├── hooks/          # 状态管理、副作用与交互逻辑（Vue 用 composables/）
  │   ├── api.ts          # 接口请求与响应类型转换
  │   ├── types.ts        # 领域类型与 DTO 定义
  │   └── utils.ts        # 纯业务计算/格式化（易单测）
  ├── components/         # 跨业务复用的基础组件
  └── lib/                # 通用基础设施（HTTP 客户端、格式化、常量）
  ```
- **状态与视图分离**：页面容器负责组装数据与事件，子组件聚焦渲染与明确回调；复杂表单、轮询、流式响应等抽成独立 Hook / Composable 或状态模块。
- **复用不靠复制粘贴**：相同校验、接口映射、样式 token 集中沉淀，不为单个页面的特例到处写硬编码判断。

## 2. TypeScript 类型纪律

- **优先严格模式**：新项目开启 `tsconfig.json` 中的 `"strict": true`。
- **禁止随手 `any`**：外部未知数据用 `unknown` 配合类型守卫或 Schema 校验（如 Zod）收窄；接口入参、返回值、组件 Props 与状态模型定义清晰类型。
- **判别联合优先于松散布尔标记**：表达加载/成功/失败或多种业务状态时，优先使用可辨识联合类型（Discriminated Union），避免同时维护一堆相互冲突的 `isLoading` / `isError` / `hasData` 标志。

```ts
// Bad: 状态松散、缺花括号、any 透传
function handleData(res: any) {
    if (!res) return;
    if (res.ok) render(res.data);
}

// Good: 清晰类型建模 + 控制语句带花括号
type FetchState<T> =
    | { status: "idle" }
    | { status: "loading" }
    | { status: "success"; data: T }
    | { status: "error"; message: string };

function renderState<T>(state: FetchState<T>): void {
    if (state.status === "error") {
        showToast(state.message);
        return;
    }
    if (state.status === "success") {
        render(state.data);
    }
}
```

## 3. 个人硬性格式规范

- **缩进与空白**：项目已有 `.editorconfig`、Prettier 或 ESLint 锁定缩进宽度时沿用项目配置；无明确配置时默认 **4 空格缩进**，禁用 Tab。
- **控制语句必带花括号并换行**：`if`、`else`、`for`、`while`、`do` 始终使用 `{}` 并换行，严禁 `if (cond) return;` 这类省略花括号的写法。
- **注释规范**：复杂副作用、异步竞态、浏览器兼容或非显而易见的交互约束用中文注释说明原因；不为显而易见的属性赋值写废话注释。
- **配置与敏感信息**：前端代码与构建产物天然对用户可见，绝不写入私有服务端密钥或本机绝对路径；环境差异通过 `import.meta.env` / `.env.example` 管理并说明默认值。

## 4. 交付前检查与子 Agent 验收

1. 运行项目已有的类型检查、Lint、测试与构建命令（如 `tsc --noEmit`、`eslint`、`vitest`、`build`）。
2. 运行本技能自带的规范自检脚本扫描本次改动（排查无 `{}` 控制语句、Tab 缩进、隐私路径与密钥）：
   ```bash
   python3 <skill-dir>/scripts/check_style.py --diff
   ```
3. 页面改动结合真实视口（桌面 + 移动端）核对核心交互，不把“编译通过”当成“页面可用”。
4. **启动独立子 Agent 验收**：把需求/验收标准、改动内容、构建测试结果与本卡片交给独立子 Agent 审查（核对需求完整性、组件分层、严格类型与规范）；拿到 `APPROVED` 才交付，否则继续修复、重测并复验。
