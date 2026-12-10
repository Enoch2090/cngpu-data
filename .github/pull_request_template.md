<!-- 贡献指南见 README.md，点亮审核标准见 spec/LIGHTING-RUBRIC.md -->

## 这个 PR 做什么

- 类型：<!-- 点亮卡片 / 新增社区项目（wip 或 verified）/ 新增国产卡 / 补充官方上游 / 新增或更新 Errata / 新增 Capability 或 Guard / 贡献真机 Baseline -->
- 卡 ID：<!-- 例如 mtt-s5000 / thead-zhenwu-810e / mtt-s4000 / dcu-z100 -->
- 改动文件：<!-- 例如 cards/mtt-s5000.json、cards/mtt-s5000/errata.json、baselines/mtt-s5000/... -->

## 改动说明

<!-- 一两句话说清解决的问题；若同一张卡已有其他项目，请说明是互补还是替代关系 -->

## 自查清单

- [ ] 本地跑过 `python3 scripts/validate.py`，输出 `OK`
- [ ] 所有外部链接均为干净的 `https://` 永久链接（无临时分享 token / 追踪参数）
- [ ] **新增/点亮项目（`cards/<id>.json`）**：仓库公开且带开源 `LICENSE`，README 写清硬件型号、卡数、驱动/SDK 与框架版本及复现步骤
- [ ] **申请点亮（`status: "verified"`）**：至少 1 项真机实测数据，附模型、卡数、精度与可复现命令/基准链接，且 `verifiedAt` 为 `YYYY-MM-DD`
- [ ] **Errata / Guard**：未在真机复现阳性前，`calibrated_positive` / `calibrated_regression` 必须保持 `null`
- [ ] **真机 Baseline（`baselines/<card>/<sdk>-<YYYY-MM>-<handle>.json`）**：已脱敏内网主机名与私有 IP

## 实测数据与复现方式（点亮项目 / 标定探针 / 上传 Baseline 时必填）

<!-- 关键数字 + 测试条件（卡型号、卡数、SDK/框架版本、精度）+ 复现命令或仓库内 benchmark 文档链接 -->
