# Java 开发与架构规范

写或修改 Java、Maven/Gradle XML 配置时遵循本文件。目标：**写清楚的面向对象代码，不写披着类外衣的过程式流水账，同时守住格式与质量红线**。

## 1. 架构选型与分层策略

- **先查现成生态，不默认手搓**：实现新能力或接入基础组件前，先评估 Spring 生态、Apache/Guava 等成熟库及现成开源系统，确认无法直接复用或二开后再自行实现。
- **已有项目**：优先沿用项目现有的架构与分包方式，不擅自推翻重来。
- **新项目默认经典三层架构**：`controller`（接口接入与参数转换）/ `service`（业务编排）/ `repository` 或 `mapper`（数据持久化），并按业务领域清晰分包，避免把所有类堆在同一个包里。
- **大型或复杂业务项目先问用户**：当项目包含多个复杂业务域、丰富状态机或长期演进诉求时，初始化前**主动询问用户倾向经典三层还是 DDD（领域驱动设计）**，并简述各自取舍；确认后再落包结构（例如 DDD 的 `interfaces` / `application` / `domain` / `infrastructure`）。
- **依赖方向清晰**：业务逻辑与外部接口、数据库、消息队列等实现细节合理隔离，避免循环依赖和牵一发而动全身的修改。

## 2. 坚持面向对象（OOP），拒绝面向过程

Java 项目中尽量用真正的面向对象设计，避免写成“**贫血数据袋子 + 万能上帝 Service**”（即实体类只有 getter/setter，所有判断和规则都塞进一个几百上千行的 `ServiceImpl` 里写流水账）。

- **行为跟随数据**：属于对象自身的状态校验、不变式保护、状态流转和派生计算，封装到领域对象、实体或值对象内部，而不是把字段全拿出来在 Service 里逐条 `if` 判断。
- **多态与组合优先于长分支**：遇到按类型、渠道、状态分叉的冗长 `if-else` / `switch`，优先用接口、多态、策略模式或组合拆解，让新增能力通过扩展实现类完成，而不是继续往旧方法里叠补丁。
- **职责单一且克制抽象**：类与方法短小聚焦，不做“什么都管”的 `CommonUtil` / `Manager` 大杂烩；同时不为炫技引入没有变化点的过度抽象。

```java
// Bad: 面向过程流水账（贫血模型 + Service 里堆满规则和无括号 if）
public void cancelOrder(Order order) {
    if (order.getStatus() == 2) throw new IllegalStateException("已发货不能取消");
    if (order.getStatus() == 3) return;
    order.setStatus(3);
    order.setCancelTime(LocalDateTime.now());
}

// Good: 面向对象（状态规则归属对象自身，Service 只做流程编排）
public class Order {
    public void cancel(LocalDateTime cancelTime) {
        if (this.status == OrderStatus.CANCELLED) {
            return;
        }
        if (!this.status.canCancel()) {
            throw new IllegalStateException("当前状态不允许取消订单: " + this.status);
        }
        this.status = OrderStatus.CANCELLED;
        this.cancelTime = Objects.requireNonNull(cancelTime, "cancelTime 不能为空");
    }
}
```

## 3. 代码基线与质量标准

- **风格基线**：项目已有明确规范时沿用项目规范；没有时以 [Google Java Style Guide](https://google.github.io/styleguide/javaguide.html) 为基线，但**缩进宽度（4 空格）与类 Javadoc 多行形态以下方硬性规范为准**。
- **质量审查**：遵循项目启用的 Sonar 规则与质量门禁；未配置 Sonar 时，参照 Sonar 常见 Java 规则审查空指针、资源关闭、异常处理、圈复杂度、重复代码与安全性。未实际执行 Sonar 扫描时不得声称通过 Sonar，也不能通过关闭规则或无依据的 `@SuppressWarnings` 掩盖问题。

## 4. 个人硬性编码规范（新增与修改代码必守）

不因存量文件里存在历史坏写法而照抄或降级，也不擅自把小改动扩大为全仓库重构。

### 4.1 缩进与空白
- 默认每级 **4 个空格**，禁用 Tab（覆盖 Google 规范的 2 空格默认；仅当项目 `.editorconfig` 或格式化插件明确锁定其他缩进宽度时沿用其配置）。

### 4.2 控制语句必带花括号并换行
- `if`、`else`、`for`、`while`、`do` 始终使用 `{}` 并换行。
- 即使是单行 `return`、`throw`、`continue`、`break` 卫语句，也**严禁省略花括号**。

```java
// Bad
if (request == null) return;
if (items.isEmpty())
    throw new IllegalArgumentException("items 不能为空");

// Good
if (request == null) {
    return;
}
if (items.isEmpty()) {
    throw new IllegalArgumentException("items 不能为空");
}
```

### 4.3 多行中文 Javadoc、注解与导入
- **所有类、接口、枚举、Record** 必须包含**多行中文 Javadoc**：`/**` 与 `*/` 独立成行，内容行以 `* ` 开头，严禁压缩成 `/** ... */` 单行形式或省略类注释。
- 若项目启用了 `google-java-format` 等会把短注释压成单行的格式化插件，优先在配置中关闭 Javadoc 压缩（如 `<formatJavadoc>false</formatJavadoc>`），或写出包含职责与边界的多行说明以保持多行形态。
- **声明注解**（如 `@Service`、`@Override`、`@Transactional`）放在声明上方且独立成行；参数与类型使用注解保留合法位置。
- **严禁使用 `import xxx.*;` 或 `import static xxx.*;` 通配符导入**。
- 关键逻辑使用中文注释解释意图、约束与设计理由，并随实现更新，不复述代码字面操作。

```java
// Bad
import java.util.*;

/** 订单服务 */
@Service public class OrderService {
}

// Good
import java.time.LocalDateTime;
import java.util.Objects;

/**
 * 订单业务编排服务。
 *
 * <p>负责协调订单创建、取消与仓储持久化，具体状态流转规则由领域对象维护。
 */
@Service
public class OrderService {
}
```

### 4.4 XML 与结构化配置（如 `pom.xml`）
- 默认 4 空格缩进（已有文件明确采用其他缩进宽度时沿用其层级宽度）。
- **父子嵌套标签必须分行并逐级缩进**，严禁把容器标签和子标签挤在同一行，不照抄同文件中压成单行的旧片段。
- 仅最内层纯文本叶节点允许单行闭合。

```xml
<!-- Bad -->
<includes><include>*.java</include></includes>

<!-- Good -->
<includes>
    <include>*.java</include>
</includes>
```

## 5. 交付前检查与子 Agent 验收

1. 运行项目已有的构建、测试、格式化或静态检查命令（如 `mvn test` / `gradle check`）。
2. 运行本技能自带的规范自检脚本扫描本次改动：
   ```bash
   python3 <skill-dir>/scripts/check_style.py --diff
   ```
3. **启动独立子 Agent 验收**：把需求/验收标准、改动内容、测试结果与本卡片交给独立子 Agent 审查（核对需求完整性、真 OOP 分层、测试有效性与硬规范）；拿到 `APPROVED` 才交付，否则继续修复、重测并复验。
4. 报告实际执行的检查、验收轮次与限制，确保新增与修改代码无上述红线违规。
