# Gemini 拓展蛋白质结构预测的边界

- **原文标题**：Gemini extends the reach of protein structure prediction
- **分类**：Gemini
- **产品**：Antigravity Blog
- **来源**：Antigravity Official Blog
- **重要度**：重大更新 (major)
- **发布时间**：2026-12-15T09:00:00+08:00
- **标签**：官方更新, Science, 新版本, 新模型
- **官方链接**：https://antigravity.google/blog/gemini-extends-protein-structure-prediction/

## 中文摘要

AlphaFold 3（AF3）等模型彻底改变了蛋白质和生物分子复合物的三维结构预测。

## 完整更新要点

- AlphaFold 3（AF3）等模型彻底改变了蛋白质和生物分子复合物的三维结构预测。但某些靶标仍然极具挑战性，尤其是已知同源序列很少、进化迅速的稀有蛋白质，以及由大量相同亚基组成的巨型复合物。为提升预测效果，Google Antigravity 中的 Gemini 智能体将 AF3 与生物学推理和迭代优化相结合，挖掘宏基因组数据库、构建更优的序列比对结果并组装大型复合物，显著提高了 CASP17“高难度蛋白质结构与复合物”组各项靶标的预测准确率。
- 我们曾在 Gemini 4 Carbon 发布公告中预告这一研究。本文将预测结果与新发布的 CASP17 实验结构进行基准比较，以检验真实预测能力，并确保 Gemini 无法从训练数据中回忆出三维结构文件。我们聚焦两大核心挑战：
- 在近海海域，褐藻利用萜烯合酶 5AT 合成特化天然产物。由于标准蛋白质目录主要收录细菌、真菌和陆生植物的蛋白质，海洋褐藻的相关数据十分稀少，因此这种酶是一个极端的进化孤儿。
- 案例 1 | 靶标 T1331（褐藻萜烯合酶 5AT）。对比基线 AF3（左，TM-score 0.40，RMSD 14.9 Å）与智能体 + AF3（右，TM-score 0.98，RMSD 1.0 Å）的预测结果；结构按逐残基 pLDDT 着色，并与实验实测结构（灰色）叠合。
- Gemini 的解决方法：基线 MSA（使用 AlphaFold Server 标准设置）仅找到少量短序列片段，且每个片段的覆盖率均低于蛋白质全长的 30%。Gemini 智能体突破标准蛋白质目录的范围，挖掘褐藻基因组数据库（Phaeoexplorer）和 PB 级测序档案（Logan SRA），找到了 9 条不重复的褐藻同源序列（来自 Dictyota dichotoma 和 Dictyopteris undulata）。仅凭这 9 条稀有序列，AF3 就在第一轮预测中得到了高置信度的折叠结构（pLDDT 达到 92）。为进一步增加序列多样性，智能体随后利用 AF3 自身预测的三维结构（主要是第一轮 pLDDT 为 92 的模型，全程未接触实验结构），通过 Foldseek 搜索预测结构数据库（AFDB50 和 MGnify-ESM30），再以两个宏基因组命中结果为锚点进行序列搜索。这一过程新增了 500 多条远缘同源序列，它们仅作为比对后的氨基酸序列加入 MSA，而非用作三维折叠模板。这套经过精心筛选的比对序列最终使预测达到 TM-score 0.98（RMSD 1.0 Å）。
- 我们评估了 15 个已公布实验结构的 CASP17 靶标，对比 Gemini 智能体生成的 MSA（蓝色）与基线 MSA（灰色）。我们从中重点介绍六个案例，涵盖单链孤儿蛋白、多拷贝微生物及病毒复合物，以及四链细菌表面包被结构。

## 官方原文

Models such as AlphaFold 3 (AF3) have transformed 3D structure prediction of proteins and biomolecular complexes.

Models such as AlphaFold 3 (AF3) have transformed 3D structure prediction of proteins and biomolecular complexes. Still, certain targets remain challenging—especially rare, fast-evolving proteins with few known relatives, and giant complexes built from many identical subunits. To improve performance, Gemini agents in Google Antigravity combine AF3 with biological reasoning and iterative refinement to mine metagenomic databases, build better sequence alignments, and assemble large complexes—delivering major accuracy gains across CASP17 targets from the “Difficult Protein Structures and Complexes” group.

Previewed in our Gemini 4 Carbon announcement , here we benchmark performance against newly released CASP17 experimental structures to test true predictive power—ensuring Gemini cannot recall 3D structure files from training. We target two core challenges:

In coastal oceans, brown algae use the enzyme terpene synthase 5AT to build specialized natural products. Because marine brown algae are sparse in standard protein catalogs—which are heavily dominated by bacteria, fungi, and land plants—this enzyme represents an extreme evolutionary orphan.

Case 1 | Target T1331 (brown-algal terpene synthase 5AT). Baseline AF3 (left, TM-score 0.40, RMSD 14.9 Å) versus Agent + AF3 (right, TM-score 0.98, RMSD 1.0 Å), colored by per-residue pLDDT and superposed onto the experimental ground truth (gray).

How Gemini solved it: The baseline MSA (standard AlphaFold Server settings) finds only a handful of tiny sequence fragments (all covering under 30% of the protein). Gemini agents looked beyond standard protein catalogs—mining brown-algal genomes (Phaeoexplorer) and petabase-scale sequencing archives (Logan SRA)—to recover 9 unique brown-algal relatives ( Dictyota dichotoma and Dictyopteris undulata ). Just those 9 rare sequences unlocked a confident first-round AF3 fold on their own (lifting confidence to pLDDT 92). To add further sequence diversity, the agents then took AF3’s own predicted 3D structures (primarily that first-round pLDDT 92 model, with no access to the experimental structure) and used Foldseek to search predicted-structure archives (AFDB50 and MGnify-ESM30), followed by a sequence search anchored on two metagenomic hits. This added over 500 distant relatives, fed back strictly as aligned amino-acid sequences inside the MSA—not as 3D folding templates. Together, this curated alignment lifted the final prediction to TM-score 0.98 (RMSD 1.0 Å ).

We evaluate the 15 CASP17 targets with released experimental structures, comparing Gemini agent-generated MSAs (blue) with the baseline MSA (gray). Across this set, we highlight six examples spanning single-chain orphans, multi-copy microbial and viral complexes, and four-chain bacterial surface coats.
