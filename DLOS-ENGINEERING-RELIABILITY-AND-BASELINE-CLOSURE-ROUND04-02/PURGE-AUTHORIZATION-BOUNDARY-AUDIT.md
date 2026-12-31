# `purge()` 授权边界只读审计报告（WP-06）

**测试代码身份：** `master @ e0171d8d45b189ed1034cab2a69570ecee786b44`
**代码位置：** `jarvis/core/sovereign.py`；**原始证据：** `evidence/wp06/l4-probe.log`（16/16 PASS）、`l4-probe-20261231-134535.json`

---

## 1. 调用链与当前暴露面

```text
SovereignGuard.purge_credentials(token, *, directive, action, target, params, now=None, reason="")
  └─ self.verify(token, directive, action, target, params, now=t)        # L845-895
       ├─ enabled / 类型 / ISSUER / HMAC 签名 / subject==redlines.tier1.owner
       ├─ triple_bio_ok / directive_hash / params_hash / action / resource_scope / target
       └─ 生效期 / 过期 / CredentialStore 中存在且未消费未结束 / execution_status=="issued"
  └─ self.store.record_destruction({...})                               # L558-596（墓碑表）
  └─ self.store.purge(token.nonce, t, reason=reason)                    # L606-630（清空凭证表）
```

- 全仓检索 `purge_credentials`：**生产 HTTP/WS/UI 代码 0 处调用**；仅 `tests/test_reserve.py`（`t_l4_18_l4_can_purge_credentials`、`t_l4_23_*`）与探针引用。因此当前**无实时 HTTP 攻击面**，且 `[reserve] sovereign_l4_enabled = false`。
- 伪造面已修：`record_destruction` 要求墓碑与库内已存在凭证的 `nonce / master_directive_id / directive_hash / action / target / params_hash` 逐字段一致且未消费；`purge()` 要求存在墓碑且未执行过，否则 `SovereignError`。L4 探针 16/16 PASS（含 `qoder_destruction_requires_credential`、`qoder_params_collision`）。

## 2. 六维授权区分（任务书强制）

| 维度 | 当前实现 | 判定 |
| --- | --- | --- |
| 调用者身份认证 | `verify()` 仅校验令牌 HMAC 与 `token.subject == redlines.tier1.owner` 字符串，**无运行时会话/主用户身份/生物证明与调用者的绑定**；入口函数签名不含 `session`、`principal` 或 `caller` | **未闭环（根因）** |
| 调用者权限验证 | 持有有效 L4 令牌且字段匹配即 `vr.sovereign = True`；未区分「谁在提交这个令牌」 | 仅令牌级，非调用者级 |
| 资源所有权 | `store.purge()` 执行 `DELETE FROM sovereign_credentials`（**全表清空**，含令牌自身凭证行）；资源归属为全局凭证库，无逐凭证所有权检查 | 全局破坏性范围 |
| 清理范围 | `nonce` 绑定本次销毁授权，但清理动作影响所有已存独立凭证；墓碑保留 `purged_count / purged_at / irrecoverable=1` | 范围由墓碑授权，影响全局 |
| 清理动作授权 | 先记墓碑再清空，顺序固定；重复调用被 `purged_at` 与凭证消费态拒绝 | 已实现（令牌+墓碑） |
| 操作审计 | 墓碑表 `sovereign_destruction_log` 保留不可恢复标记；失败时 `SovereignGuard._reject` 写拒绝审计；但 `CredentialStore.purge()` 本身**未向主 `AuditLog` 写一条独立成功审计记录** | 部分闭环，建议补主审计 |

## 3. 异常与重复调用行为

- 无墓碑直接 `store.purge()` → `SovereignError("没有销毁授权记录，拒绝清空独立授权凭证")`。
- 墓碑与凭证字段不一致或凭证已消费 → `record_destruction` 抛 `SovereignError`。
- 同一墓碑重复 `purge()` → `SovereignError("该销毁授权已执行过")`。
- 已消费 nonce 重放 → `verify()` 拒绝；`consume_nonce()` 原子消费防重放。

## 4. 结论与授权边界

**CONFIRMED（D-06）：** `purge()` 的伪造面与墓碑顺序已闭环，但**「调用者身份 = 主用户」的独立运行时绑定仍未闭环**；L4 探针 16/16 PASS 不能替代该结论（探针仅验证令牌侧与墓碑约束）。

**当前风险受控原因：** 开关默认关、生产代码 0 调用、无 HTTP 入口。**接入 L4 真实执行链路前必须完成修复**。本工作包仅只读复核，未修改 `purge()`，未接入新执行链路；修复方案与独立授权请求见 `FIX-PROPOSALS-AND-AUTHORIZATION-REQUESTS.md`。
