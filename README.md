# Consensus Factor Clustering

简体中文 | [English](README.en.md)

`skill-consensus-factor-clustering` 将八种训练期因子聚类结果转换为因子两两共现频率，再对共识距离执行 Average-linkage，从多种几何假设中提取相对稳定的因子群，并输出真实代表因子、稳定性诊断和完整审计证据。

## 适用边界

- 适用于单一聚类方法结果不稳定、希望比较多种预声明方法共同结构的因子去冗余任务。
- 候选池、Train 区间、基础方法集合、簇数、预处理、参数和随机种子必须在运行前冻结。
- 任一基础方法失败时整个共识运行失败，不能静默删掉该方法后改变投票分母。
- 共识仅衡量聚类结构一致性，不证明经济机制一致或未来收益有效。

## 技术流程

```mermaid
flowchart LR
 A[Train 因子曲线] --> B[校验、方向统一与质量评分]
 B --> C[八种冻结基础聚类]
 C --> D[八组因子标签]
 D --> E[两两同簇频率矩阵]
 E --> F[共识距离 1 - agreement]
 F --> G[Average-linkage + 固定 K]
 G --> H[稳定性诊断与真实代表因子]
 H --> I[ranked-factor-set 与审计收据]
```

## 输入契约

输入为 CSV 或 Parquet 长表：

| 列 | 必需 | 含义 |
|---|---:|---|
| `date` | 是 | 因子曲线观测日期 |
| `factor` | 是 | 稳定且唯一的候选因子 ID |
| `ic` | 是 | 每日因子 IC |
| `layer_spread` | 是 | 每日多空层收益差 |
| `layer_N` | 否 | 分层收益，用于质量和单调性评分 |

可选 JSON manifest 用于冻结候选因子全集。默认拒绝非法日期、重复 `(date,factor)`、非有限值和不完整 Train 曲线；只有显式传入 `--impute-missing` 才允许按因子/通道使用 Train 中位数填补。Train 平均 IC 为负的因子会统一翻转 IC 与 spread，并反转可选分层顺序。

## 冻结的基础方法

| 方法 | 几何或目标 |
|---|---|
| Average-linkage | IC/spread 相关距离的平均簇间距离 |
| Complete-linkage | IC/spread 相关距离的最远簇间距离 |
| Ward | 标准化 IC/spread 欧氏空间中的方差增量 |
| Spectral | 相关距离 RBF affinity 上的谱嵌入 |
| BIRCH | PCA embedding 子簇后进行 Ward 合并 |
| Gaussian Mixture | PCA embedding 上的对角协方差概率聚类 |
| Standard K-Means | PCA embedding 上的质心聚类 |
| Greedy K-Medoids | 相关距离上的真实 medoid BUILD 选择 |

八种方法等权。方法集合和每种方法的参数都会写入元数据，不允许在查看 Valid/OOS 后增删或重新赋权。

## 共识矩阵与最终聚类

设第 `m` 种方法为因子 `i` 产生标签 `z_m(i)`，基础方法数 `M=8`：

```text
A(i,j) = (1/M) * sum_m 1[z_m(i) = z_m(j)]
D(i,j) = 1 - A(i,j)
```

`A(i,j)` 表示两个因子在多少比例的基础方法中同簇。实现强制要求共识矩阵有限、对称、值域在 `[0,1]` 且对角为 1。最终对 `D` 执行 Average-linkage，并按预先声明的 K 切树。

## 稳定性与代表因子

每个因子输出两类诊断：

```text
cluster_stability(i)
  = i 与最终簇内其他成员的平均共识概率

representative_stability(i)
  = i 在基础方法中成为代表的次数 / 8
```

单因子簇的 cluster stability 定义为 1。这两个字段用于解释结构稳定性，不直接替代最终选择规则。最终每簇仍按照：

```text
selection_score = 0.80 * robust_quality + 0.20 * consensus_centrality
```

选择原始真实因子。稳健质量综合年度 ICIR、年度 spread ratio 和可选分层单调性；中心性奖励簇内平均共识距离较小的因子。

## 参数

| 参数 | 含义 |
|---|---|
| `--curves` | 训练期曲线 CSV/Parquet |
| `--n-clusters` | 预先冻结的最终簇数，可重复传入 |
| `--gamma` | Spectral 基础方法的 RBF 参数 |
| `--manifest` | 可选冻结候选清单 |
| `--impute-missing` | 显式启用 Train 中位数填补 |
| `--random-state` | 所有随机基础方法的公共种子 |
| `--train-start / --train-end` | 闭区间 Train 边界 |

多个 K 分别写入 `k_<K>/`，程序不会使用 Valid/OOS 自动选择 K。

## 输出产物

| 产物 | 用途 |
|---|---|
| `ranked_factor_set.json` | QuantSkills `ranked-factor-set` 1.0.0 主结果 |
| `cluster_assignments.csv` | 最终簇、质量、中心性、两类稳定性和代表标记 |
| `consensus.npy` | `N × N` 共识概率矩阵 |
| `base_labels.npy` | `8 × N` 基础方法标签 |
| `train_distance.npy` | 最终共识距离矩阵 |
| `linkage.npy` | 共识距离的 Average-linkage 层次树 |
| `method_metadata.json` | 基础方法、参数、规则和 Train 审计 |
| `audit_receipt.json` | 输入/输出 SHA256、数量和边界收据 |
| `factor_order.json` | 所有 NPY 数组对应的稳定因子顺序 |

## 失败策略与复现

以下情况不会降级执行，而是明确失败：

- 任一基础方法参数非法、未收敛或未产生 K 个非空簇；
- 共识矩阵非有限、不对称、越界或对角不为 1；
- 输入曲线不完整且未授权填补；
- K 超出可用因子数；
- 输出目录非空或位于 Skill 源目录内。

相同输入、候选顺序、Train 边界、K、gamma 和随机种子应产生相同基础标签、共识矩阵和最终代表。

## 复杂度与限制

- 共识矩阵和多种距离/affinity 产物需要 `O(N²)` 内存。
- 总运行成本包含八种基础方法，明显高于单一聚类。
- 等权投票不代表八种方法具有相同统计质量，只是预声明的透明集成规则。
- 若多种方法共享同一底层距离或 embedding，它们并非完全独立证据。
- 共识稳定不等于样本外收益稳定。

完整公式和实现映射见 [算法说明](references/algorithm.md)。

## 研究披露

- 数据来源：仅使用公开数据、用户提供数据或用户有权使用的材料，并记录数据血缘。
- 假设：明确时间语义、候选池、方向、缺失值、标签可用性及八种方法等权假设。
- 参数：保存 Train 边界、K、gamma、种子、预处理和所有基础方法参数。
- 限制：披露样本依赖、方法相关性、计算成本和未覆盖市场环境。
- 风险边界：所有产物仅用于量化研究与教育，不构成投资建议或收益保证。

## 可运行实现

```bash
python -m pip install -r requirements.txt
python scripts/run_consensus.py \
  --curves /path/to/train_curves.csv \
  --n-clusters 20 \
  --gamma 1.0 \
  --output-dir /path/to/output \
  --train-start 2020-01-01 \
  --train-end 2023-12-31 \
  --random-state 7
python -m pytest -q
```

## 入口与状态

- `SKILL.md`：权威 Skill 指令与 QuantSkills frontmatter。
- `references/algorithm.md`：基础集合、共识公式、稳定性和复杂度。
- `references/protocol.md`：时间边界、输入审计和输出验收。
- `scripts/README.md`：CLI 快速参考。
- Catalog：`02.factor-selection`
- Workflow：`factor-screening`
- Validation：`runnable`
- License：`GPL-3.0-only`

