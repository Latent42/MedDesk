# MedGemma 2 Q8 青光眼二分类评测

> [数据来源、使用条件与必需引用](DATA_USE.md)。本仓库没有授予医学图像使用权。

## 范围

本次使用 [公开整理版 zju-eye-pretrain](https://huggingface.co/datasets/MaybeRichard/zju-eye-pretrain/tree/ef6b1bd2dd67ba2c1b456fc6ff5c6106b60738cb) 的彩色眼底照片。文件、版本和 SHA-256 见 sources.json 和 fetch.py。所有指标均以该整理版的图像级标签为准，未与原始病例记录逐例核对。

| 数据组 | 纳入 | 阳性 | 阴性 | 标签处理 |
|---|---:|---:|---:|---|
| Drishti-GS | 101 | 70 | 31 | drishti_folder 的 glaucoma / normal |
| RIM-ONE DL | 485 | 172 | 313 | folder_label 的 glaucoma / normal |
| REFUGE 系列 | 400 | 40 | 360 | public_refuge2_disc_cup 的 expert_label。阴性须同时满足诊断列表为空和 severity 为 none |

REFUGE 采用整理版第一分片中带标签的训练图，未使用隐藏测试集。第一分片另有 552 条无分类标签，全部排除。[整理版 REFUGE2 标签映射](https://huggingface.co/datasets/MaybeRichard/zju-eye-pretrain/blob/ef6b1bd2dd67ba2c1b456fc6ff5c6106b60738cb/code/adapter_refuge2.py) 说明分类标签仅在训练部分可用。未将无标签图像计作阴性。另两组使用整理版全部图像，没有训练或拟合阈值。以上均非官方竞赛成绩，不能确认预训练数据是否有重叠。

## 推理与统计

远程 llama.cpp 服务加载 medgemma-2-26B-A4B-it-UD-Q8_K_XL.gguf 和 mmproj-BF16.gguf。每次请求仅发送一张 RGB 图像及相同英文提示，保持长宽比，最长边限制为 512 像素，不放大，JPEG 质量 95。没有向模型提供文件名、分组、标签、掩膜或历史对话。没有新增视盘裁剪。RIM-ONE 原始输入已有局部裁剪。

> Classify this retinal fundus photograph for glaucoma based on optic nerve head appearance. Consider neuroretinal rim thinning, notching, cupping and retinal nerve fiber layer defects. Answer only G for glaucoma or N for non-glaucoma.

取首个输出位置的 G 和 N 两个候选 token 的概率，计算 G / (G + N)。使用温度 1，禁用思考，阈值预设为 0.5，等于阈值归为阳性。预测用两者的相对分数，不使用随机采样出的字符。分数未经校准。此任务明确指定青光眼，和先前的开放式眼底问答不同。单次评测无法判断量化是否导致错判。

- summary.csv 含各组 TP、FN、TN、FP、灵敏度、特异度、假阴性率、ROC AUC、准确率和重复计数。逐图 CSV 中 label 为参考标签，prediction 为模型分类，1 表示阳性。seconds 为单张处理时长，sha256 为整理版输入图像字节的哈希值。
- 灵敏度 = TP / (TP + FN)，特异度 = TN / (TN + FP)，假阴性率 = FN / (TP + FN)。AUC 用连续分数计算，另用阳性与阴性两两比较交叉验证。
- AUC 95% 区间取 3000 次组内按标签分层的图像级 bootstrap 百分位数，随机种子 20261226。未按患者或双眼聚类，区间可能偏窄。exact_repeats 只检查字节完全一致的图片。
- 各组阳性比例、设备和视野差别较大，结果分组报告。不能直接外推到临床，不能当作患者的患病概率或诊断。

## 复现

仅在已取得适用许可且具备相同整理版文件时复现。将获准使用的分片放在本地 `eval/data/` 下，分别命名为 `drishti.parquet`、`rimone.parquet` 和 `refuge.parquet`。原始数据格式不能直接替代这些分片。Python 3.11+ 的 `fetch.py` 仅在本机校验文件，不下载数据。下一步 `bench.ps1` 会通过 SSH 将图像发送到配置的服务器，请先确认符合数据协议。

在项目根目录用 PowerShell 运行。依赖版本见 eval/requirements.txt，远端需已启动项目模型服务，使用已有 SSH 密钥。

```powershell
python eval/fetch.py
.\eval\bench.ps1 drishti rimone refuge
python eval/verify.py
python eval/report.py
```

推理按图像 ID 断点续跑。完整重跑请在新的项目副本中保留脚本、sources.json 及 data 数据目录，使用空的预测输出目录，避免与已有结果混合。verify.py 独立复核源文件哈希、逐图标签和图像对应关系。report.py 生成 summary.csv 和 roc.png。

## 本次结果

986 张图像均已完成预测并通过文件及逐图校验，按字节哈希无重复。分类阈值固定为 0.5。

| 数据组 | TP | FN | TN | FP | 灵敏度 | 特异度 | 假阴性率 | AUC（95% 区间） |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Drishti-GS | 59 | 11 | 12 | 19 | 84.3% | 38.7% | 15.7% | 0.657（0.533–0.775） |
| RIM-ONE DL | 151 | 21 | 7 | 306 | 87.8% | 2.2% | 12.2% | 0.492（0.435–0.548） |
| REFUGE 有标签子集 | 20 | 20 | 252 | 108 | 50.0% | 70.0% | 50.0% | 0.622（0.526–0.712） |

RIM-ONE DL 上 485 张中 457 张判为阳性，AUC 接近随机排序。REFUGE 子集漏掉了 40 张阳性中的 20 张。当前配置缺乏跨数据集稳定性，不支持独立筛查用途。

![ROC 曲线](roc.png)
