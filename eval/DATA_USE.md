# 眼底评测数据来源与使用范围 · Evaluation data

本仓库提供评测程序、文件校验信息、汇总指标和 ROC 图。图像、掩膜、逐图标签和逐图预测均未发布。源数据的使用条件独立于仓库代码许可。请先向数据提供方核对研究用途、访问方式、机构及处理地点的授权。未经许可，请勿将图像上传给外部推理服务。

The published metrics describe a research experiment on a [third-party compilation](https://huggingface.co/datasets/MaybeRichard/zju-eye-pretrain/tree/ef6b1bd2dd67ba2c1b456fc6ff5c6106b60738cb) by MaybeRichard. The collection carries mixed terms. Its availability and the [checksums](sources.json) do not establish permission to copy, redistribute or use any particular dataset. Obtain access from the rights holders. Only use an inference host covered by your authorization.

## Drishti-GS / GS1

**Provided by Medical Image Processing (MIP) group, IIIT Hyderabad.**

[提供方条款](https://cvit.iiit.ac.in/projects/mip/drishti-gs/mip-dataset2/Terms.php)规定学术研究用途，描述的任务为视盘与视杯分割。商业使用须事先获得许可，数据共享限于条款允许的团队范围。评测采用整理版图像级标签。复现分类实验前请核实该用途是否在授权内。

- J. Sivaswamy et al. [Drishti-GS retinal image dataset](https://cvit.iiit.ac.in/mip/datasets.html), ISBI 2014.
- J. Sivaswamy et al. *A Comprehensive Retinal Image Dataset for the Assessment of Glaucoma from the Optic Nerve Head Analysis*. JSM Biomedical Imaging, 2015.

## RIM-ONE DL

[MIAG, Universidad de La Laguna](https://github.com/miag-ull/rim-one-dl) 限定研究与教育用途，禁止复制、再分发和未经许可的商业利用。原作者要求可比评测使用原始划分。此处对整理版 485 张图作零样本描述性统计，没有据此训练或调参，不应与其官方基准直接排名。

- F. J. Fumero Batista, T. Diaz-Aleman, J. Sigut, S. Alayon, R. Arnay and D. Angel-Pereira. [RIM-ONE DL](https://doi.org/10.5566/ias.2346). Image Analysis & Stereology 39(3), 161–167, 2020.

## REFUGE / REFUGE2

依据[赛事规则](https://refuge.grand-challenge.org/Rules/)与[引用说明](https://refuge.grand-challenge.org/Citation/)标明来源。仅使用整理版首分片中带标签的训练数据。未使用隐藏测试数据，未向赛事提交成绩。赛事允许引用研究成果不等于允许镜像分发图像。请遵守实际获取版本的访问协议。

- J. I. Orlando et al. [REFUGE Challenge](https://doi.org/10.1016/j.media.2019.101570). Medical Image Analysis 59, 101570, 2020.
- H. Fang et al. [REFUGE2 Challenge](https://arxiv.org/abs/2202.08994), 2022.

## Reproduction boundary

The local checker expects the three exact Parquet shards described in the manifest. Raw files from the original providers have different formats. A checksum match establishes file identity only. Do not redistribute input data or image-level output with forks or releases. The evaluation is independent of the synthetic OCT demonstration.
