%#!latex
\documentclass[submit]{elex2024}
% ================= 文档类型设置 =================
\let\uline\underline

\type{LETTER}

% ================= 宏包设置 =================
% 加载类文件未包含的额外宏包
\usepackage{algorithm}
\usepackage{algpseudocode}

\setcounter{page}{1} % 设置起始页码，通常投稿时设为 1
%\breakauthorline{}% 用于在第 n 位作者后强制换行 (如果作者太多)

% ================= 论文基本信息 =================
%\field{Engineering Sciences}         % 领域分类，例如：Engineering Sciences 等
%\SpecialIssue{} % 如果是特刊投稿，在此填写特刊名称
%\SpecialSection{}% 同上，如果是特别板块
%\theme{}        % 主题

\title{S-COPU: 面向硬件加速运动规划的球体级推测调度}         % 【必填】论文标题



% ================= 作者列表 (IEICE 特有格式) =================
% 语法解释：
% \authorentry{姓名}{会员等级}{单位标签}[当前单位标签]\MembershipNumber{会员号}
% 会员等级代码：m (Member), sm (Senior Member), f (Fellow), n (Non-member, 非会员), s (Student Member)
% 单位标签：对应下方 \affiliate 命令中的标签
\author{Hui Lan}{1}[elex@ieice.org]<1234567, 0000-0000-0000-0000>%%%
\author{Kai Huang}{2}
\author{Dongliang Xiong}{3}

% ================= 作者单位 =================
% 标签 (affiliate label) 必须与上方 authorentry 中的一致
\affiliate{1}{Dept. of Electrical Engineering, ELEX University, Minato-ku, Tokyo 105-0011, Japan}
\affiliate{2}{School of Micro-NanoElectronics, Zhejiang University, Hangzhou, China, huangk@zju.edu.cn}
\affiliate{3}{Collage of Electrical Engineering, Zhejiang University, Hangzhou, China, xiongdl@zju.edu.cn}
% 以下期刊元数据（卷号、期号、DOI、日期等）在投稿阶段可保持默认或根据要求填写 

\vol{21} 

\no{1} 

\doi{10.1587/elex.XX.XXXXXXXX} 

\received{2024/10/10} 

\accepted{2024/10/10} 

\publicized{2024/12/31} 

\copyedited{2024/12/31}



%================文章内容=================

\begin{document}
\maketitle % 生成标题、作者栏

% ================= 摘要与关键词 =================
\begin{abstract}
碰撞检测仍然是机器人运动规划中的关键瓶颈。现有的硬件加速器在应用于现代多球体机器人模型时，存在\textit{粒度不匹配}问题，导致连杆级预测效率低下。我们提出了 S-COPU，一种球体级推测调度架构，它将预测粒度与几何表示相对齐。通过利用并行空间哈希和“先生成后预测”的流水线，S-COPU 减少了约 25% 的昂贵几何查询，并在高杂乱环境中实现了 14.9% 的端到端延迟降低。
\end{abstract}

\begin{keywords}
运动规划, 碰撞检测, 硬件加速, 空间哈希, 推测调度
\end{keywords}

\begin{classification}
IC (集成电路 (存储器, 逻辑, 模拟, 射频, 传感器))
\end{classification}

% ================= 正文部分 =================
% ================= Introduction =================
\section{引言}

运动规划是自主机器人在动态环境中运行的一项基本能力，支持从工业组装到人机协作的各种任务。然而，碰撞检测 (CD) 仍然是主要的计算瓶颈，通常占据 RRT* 和 PRM 等基于采样的算法总规划时间的 90% 以上\cite{pan2012gpu,shah2023energy,karaman2011sampling}。为了解决这一延迟挑战，最近强调向机器人专用架构转变的调查突出了对高能效硬件加速器的迫切需求\cite{xu2022toward,wan2022robotic}。

为了确保安全并实现高效的距离查询，现代运动规划框架（例如 cuRobo~\cite{sundaralingam2023curobo}）越来越多地采用\textit{基于球体的建模}，其中复杂的机器人连杆由\textbf{多球体表示}近似，而不是定向包围盒 (OBB)。虽然之前的硬件加速器如\cite{murray2016robot} 开创了基于电路的碰撞检查，以及最近的 FPGA 方法解决了最短路径问题\cite{esteves2024analysis}，但它们主要集中在简单的几何形状或图搜索阶段。最先进的碰撞预测器 COPU~\cite{shah2024collision} 利用硬件单元将\textit{连杆的几何中心}哈希到碰撞历史表 (CHT) 中。

% --- Figure 1: Mismatch Illustration --- 
\begin{figure}[t]
    \centering
    % --- 子图 (a) Rotation Sensitivity ---
    \begin{minipage}{\linewidth} 
        \centering
        % 建议宽度稍微调大一点点，让文字更清楚
        \includegraphics[width=0.95\linewidth]{figs/OBB_Sphere.png} 
        \centerline{\footnotesize (a) 旋转敏感性 (方向混叠)}
    \end{minipage}
    

    \vspace{0.8em} % 增加间距，避免拥挤
    
    % --- 子图 (b) Spatial Discrepancy ---
    \begin{minipage}{\linewidth}
        \centering
        \includegraphics[width=0.6\linewidth]{figs/Granularity_Mismatch.png}
        \centerline{\footnotesize (b) 空间差异}
    \end{minipage}
    
    \vspace{0.5em}
    
    % --- Caption ---
    \caption{粒度不匹配示意图。(a) 旋转敏感性导致中心基哈希中的方向混叠。(b) 空间差异导致连杆级预测中的误报。}
    \label{fig:mismatch}

\end{figure}

然而，这种基于中心的哈希本质上丢弃了方向信息，当应用于现代基于球体的模型时，会导致严重的\textbf{粒度不匹配}。如图~
ef{fig:mismatch}(a) 所示，基于中心的预测遭受\textbf{方向混叠}的影响：截然不同的“安全”和“碰撞”状态映射到完全相同的哈希索引，因为连杆中心在旋转过程中保持静止。此外，图~
ef{fig:mismatch}(b) 揭示了\textbf{空间差异}问题。由于单个连杆内的组成球体表现出不同的碰撞状态，连杆级预测器不可避免地会将安全球体标记为\textbf{假阳性 (FP)}，从而导致冗余的几何计算。此外，如果连杆中心被预测为安全而远端球体处于碰撞状态，它可能无法检测到碰撞，从而导致涉及安全的\textbf{假阴性 (FN)}。S-COPU 通过在球体级别正确识别\textbf{真阴性 (TN)} 来解决这个问题，从而实现几何查询的精确推测调度。

在这封信中，我们提出了 \textbf{S-COPU}，一种\textbf{球体级推测调度}架构，以解决这种粒度不匹配问题。与之前在粗略连杆级别预测碰撞的工作不同，我们的方法基于单个球体的精确空间坐标执行细粒度预测。我们证明，通过将预测粒度与检测粒度对齐，我们可以显着提高预测的召回率和精度。至关重要的是，通过利用构造性空间哈希原理，我们的方法在不增加片上存储器大小的情况下适应了增加的预测点数量。

本文的主要贡献总结如下：
\begin{itemize}
    \item 我们确定了现有碰撞预测加速器在处理基于球体的机器人模型时存在的粒度不匹配问题（方向混叠和空间差异）。
    \item 我们提出了一种集成球体级哈希和推测性查询调度的硬件架构，通过牺牲廉价的 SRAM 带宽来减少昂贵的几何计算。
    \item 在 7 自由度机器人上的实验结果表明，在高杂乱环境中，与最先进的连杆级预测器~\\cite{shah2024collision} 相比，我们的方法将碰撞检测查询 (CDQ) 减少了约 25%。
\end{itemize}

% ================= Proposed Method =================
\section{提出的方法}
\label{sec:method}

\subsection{系统概述}
\label{subsec:overview}

基准架构 COPU~\\cite{shah2024collision} 采用“先预测后生成”的流水线来最小化计算开销。如图~
ef{fig:flow}(a) 所示，硬件首先哈希机器人连杆的几何中心以查询 CHT。只有当预测到碰撞时，系统才会生成详细的包围体进行相交测试。虽然对单体连杆有效，但它为现代规划器中广泛使用的\textbf{基于球体的模型}创造了一个关键盲点~\\cite{sundaralingam2023curobo}。由于连杆中心通常远离其组成球体，基准预测器的召回率较低。

为了解决这个问题，我们提出了 \textbf{S-COPU (基于球体的 COPU)}，它将加速流水线重构为“先生成后预测”的流程，如图~
ef{fig:flow}(b) 所示。与基准不同，S-COPU 将\textit{球体生成单元}移动到预测阶段的前端。这种架构反转允许预测器在做出调度决策\textit{之前}访问连杆内每个组成球体的精确空间坐标，有效地绕过了连杆中心预测中固有的方向模糊性。通过将预测粒度与底层碰撞检测粒度对齐，S-COPU 实现了对单个球体而不是整个连杆的推测调度。

% [在此处插入 Figure 2 代码]
\begin{figure}[t]
    \centering
    % --- 子图 (a) Baseline Flow ---
    \begin{minipage}{\linewidth}
        \centering
        % 请准备一张名为 flow_baseline.pdf 的图片
        % 内容：Link Conf -> [Center Hash] -> CHT -> [Check] --(unsafe)--> [Sphere Gen] -> CDU
        \includegraphics[width=0.95\linewidth]{figs/flow_baseline.png}
        \centerline{\footnotesize (a) 基准：先预测后生成流程}
    \end{minipage}
    

    \vspace{0.5em} 
    
    % --- 子图 (b) S-COPU Flow ---
    \begin{minipage}{\linewidth}
        \centering
        % 请准备一张名为 flow_proposed.pdf 的图片
        % 内容：Link Conf -> [Sphere Gen] -> Spheres -> [Parallel Hash] -> CHT -> [Check] --(unsafe)--> CDU
        \includegraphics[width=0.95\linewidth]{figs/flow_proposed.png}
        \centerline{\footnotesize (b) S-COPU：先生成后预测流程}
    \end{minipage}
    
    \caption{预测流水线对比。(a) 使用连杆中心的基准先预测后生成流程。(b) 启用球体级预测的 S-COPU 先生成后预测流程。}
    \label{fig:flow}

\end{figure}

\subsection{球体级预测算法}
\label{subsec:algorithm}

为了解决粒度不匹配问题，我们采用以球体为中心的推测策略。详细的执行流程在 \textbf{算法~
ef{alg:scopu_flow}} 中正式定义。

% --- 伪代码插入开始 ---
\begin{algorithm}[t]
\caption{球体级推测碰撞检测}
\label{alg:scopu_flow}
\begin{algorithmic}[1]
    \renewcommand{\algorithmicrequire}{\textbf{输入:}}
    \renewcommand{\algorithmicensure}{\textbf{输出:}}
    

    \Require 机器人配置 $q$, $CHT$, 阈值 $S$
    \Ensure 碰撞状态 (真/假)
    
    \State \textit{// 阶段 1：球体生成 (预计算)}
    \State $Spheres \leftarrow \text{正向运动学}(q)$
    
    \State \textit{// 阶段 2：并行预测}
    \ForAll{$s \in Spheres$} \Comment{由 $P$ 个预测器并行执行}
        \State $idx \leftarrow \text{Hash}(s.center)$ 
        \State $(C_{coll}, C_{noncoll}) \leftarrow CHT[idx]$
        
        \If{$C_{coll} > C_{noncoll} \cdot S$}
            \State \textbf{入队} $s$ 到 $Q_{COLL}$ \Comment{高优先级队列}
        \Else
            \State \textbf{入队} $s$ 到 $Q_{NONCOLL}$ \Comment{低优先级队列}
        \EndIf
    \EndFor
    
    \State \textit{// 阶段 3：推测执行 (CDU)}
    \While{$Q_{COLL} \neq \emptyset \lor Q_{NONCOLL} \neq \emptyset$}
        \If{$Q_{COLL} \neq \emptyset$}
            \State $s_{target} \leftarrow \textbf{出队 } Q_{COLL}$
        \Else
            \State $s_{target} \leftarrow \textbf{出队 } Q_{NONCOLL}$
        \EndIf
    
        \State $IsColliding \leftarrow \text{几何检查}(s_{target}, Environment)$
        \State $\text{更新CHT}(s_{target}, IsColliding)$
        
        \If{$IsColliding$ 为 \textbf{真}}
            \State \Return \textbf{真}
        \EndIf
    \EndWhile

\State \Return \textbf{假}
\end{algorithmic}
\end{algorithm}
% --- 伪代码插入结束 ---

\noindent \textbf{算法概述：}
算法~
ef{alg:scopu_flow} 中的工作流反转了传统流水线。我们不再依赖静态连杆中心，而是首先生成所有组成球体的精确世界坐标（阶段 1）。在阶段 2 中，我们通过使用每个球体中心的\textbf{最高有效位 (MSBs)}，将基于坐标的哈希~\\cite{shah2024collision} 调整为球体级别。这种映射确保预测索引直接反映几何体的空间占用情况，使调度器能够根据各个球体的碰撞风险将其分类到优先级队列 ($Q_{COLL}$/$Q_{NONCOLL}$) 中（阶段 3）。

\noindent \textbf{为什么内存不会爆炸：}
至关重要的是，跟踪更多的点 ($N_{spheres} \gg N_{links}$) 并不需要更大的 CHT。内存占用严格取决于\textbf{空间地址范围}（由工作空间体积和离散化精度 $\Delta$ 定义）和条目位宽，而与查询点的数量无关。正如第~
ef{sec:results} 节中所证实的，S-COPU 在基准的 4KB 预算内保持了高精度，利用固定地址空间在不扩展资源的情况下适应细粒度查询。

\subsection{并行硬件架构}
\label{subsec:arch}

\begin{figure}[t]
    \centering
    \includegraphics[width=\linewidth]{figs/architecture.png}
    \caption{S-COPU 的硬件微架构，具有上游球体生成和向量化碰撞预测器。}
    \label{fig:arch}
\end{figure}

为了实现所提出的球体级推测调度，我们重新设计了硬件流水线，如图~
ef{fig:arch} 所示。与基准架构~\\cite{shah2024collision} 相比，S-COPU 引入了两个关键的架构修改：

\noindent \textbf{1) 流水线重排序 (早期球体生成):}
在基准架构中，几何图元仅在预测碰撞后或检测阶段才被懒惰生成。相比之下，S-COPU 通过将\textbf{球体生成单元}重新定位到紧随正向运动学引擎之后来重构流水线。这种架构转变确保所有组成球体的世界坐标在预测阶段\textit{之前}计算出来。这种“早期生成”策略为碰撞预测器提供了细粒度哈希所需的精确空间数据（算法~
ef{alg:scopu_flow}），使系统能够在球体级别而不是粗略的连杆级别过滤任务。

\noindent \textbf{2) 向量化碰撞预测器:}
从连杆级到球体级预测的转变将查询频率增加了 $K$ 倍（每个连杆的球体数）。为了防止预测阶段成为瓶颈，我们并行化了预测逻辑。S-COPU 部署了一组 $P$ 个\textbf{并行碰撞预测器}（在我们的实现中 $P=4$，根据经验与球体生成吞吐量匹配）。每个预测器独立运行以处理球体坐标流，并行执行哈希和表查找。由于这些预测器完全依赖于轻量级整数算术（如第~
ef{subsec:overhead} 节所述），这种 4 路并行化产生的面积开销可以忽略不计，同时确保预测吞吐量与上游生成单元的突发速率相匹配。

% =========== sec 3 Theoretical Cost Analysis ============ 
\section{理论成本分析}
\label{sec:theory}

在本节中，我们建立一个数学模型来量化碰撞检测的预期计算成本。该分析旨在建立推测调度可实现的效率增益的理论上限。

\subsection{问题表述与假设}
\label{subsec:formulation}

我们将碰撞检测阶段建模为对总共 $N$ 个几何图元（球体）集合的全局搜索问题，表示为 $\mathcal{S} = \{s_1, s_2, \dots, s_N\}$。对于本工作中使用的 7 自由度 KUKA LBR iiwa 机器人，该模型包含分布在 7 个连杆上的 $N=22$ 个球体。几何检查阶段遵循\textbf{提前退出}策略：一旦识别出第一个碰撞球体，过程立即终止。

为了使推导在分析上易于处理，我们引入以下统计假设：
\begin{itemize}
    \item \textbf{假设 1 (伯努利试验):} 每个球体的碰撞状态被建模为一个伯努利随机变量。设 $X_i \in \{0, 1\}$ 表示球体 $s_i$ 的状态，其中 $X_i=1$ 表示碰撞。
    \item \textbf{假设 2 (独立性):} 我们假设碰撞事件是独立同分布的 (i.i.d.)。即，$P(X_i=1 | X_j=1) = P(X_i=1) = P$，其中 $P$ 是先验碰撞概率。
\end{itemize}
虽然现实世界的障碍物表现出空间相关性（违反假设 2），但这种理想化模型为评估最大熵条件下的算法效率提供了必要的基准。

\subsection{几何查询的期望}
\label{subsec:derivation}

我们将成本 $K$ 定义为终止前执行的几何查询数量。

\noindent \textbf{1) 基准 (随机调度):} 在没有预测的情况下，球体以随机顺序进行检查。过程恰好在第 $k$ 步终止的概率是 $P(1-P)^{k-1}$。对所有可能性求和，预期成本 $E_{base}$ 由几何分布控制：
\begin{equation}
\label{eq:base}
    E_{base} = \sum_{k=1}^{N} k \cdot P(1-P)^{k-1} = \frac{1 - (1-P)^N}{P}
\end{equation}

\noindent \textbf{2) 推测调度 (S-COPU):} 我们的方法基于精度为 $A$ 和召回率为 $C$ 的预测器重新排序序列。集合 $\mathcal{S}$ 被划分为高优先级队列 $\mathcal{Q}_{coll}$（预测为阳性）和低优先级队列 $\mathcal{Q}_{noncoll}$（预测为阴性）。
通过对 $\mathcal{Q}_{coll}$ 的大小应用全期望公式，我们推导出预期成本 $E_{pred}$ 为：
\begin{equation}
\label{eq:pred}
    E_{pred} = \frac{1 - (1 - CP)^N}{A} + \frac{(1 - CP)^N - (1-P)^N}{P_{rem}}
\end{equation}
其中 $P_{rem} = \frac{(1-C)P}{1-CP/A}$ 是 $\mathcal{Q}_{noncoll}$ 中球体的条件碰撞概率。

\subsection{模型验证}
\label{subsec:validation}

为了验证推导期望的正确性（公式~
ef{eq:pred}），我们在假设 1 和 2 定义的严格 i.i.d. 条件下进行了广泛的蒙特卡洛模拟（$10^4$ 次试验）。

如图~
ef{fig:theory_val} 所示，模拟结果在各种精度水平上与理论曲线严格一致。观察到理论公式与数值模拟之间的最大相对误差\textbf{小于 1.5\%}
。这证实了我们在定义的问题范围内推导的数学严谨性。

% --- 插入fig 4 验证图 ---
\begin{figure}[t]
    \centering
    \includegraphics[width=0.95\linewidth]{figs/analysis_simulation_vs_formula.png}
    \caption{针对蒙特卡洛模拟的理论模型验证。子图 (a)--(d) 分别显示了变化概率 $P$、召回率 $C$、精度 $A$ 和球体计数 $N$ 的影响。}
    \label{fig:theory_val}
\end{figure}
% -------------------

% =================sec 4 Experimental Results===================
\section{实验结果}
\label{sec:results}

\subsection{方法论}
\label{subsec:setup}

\noindent \textbf{基准:} 我们使用 7 自由度 KUKA LBR iiwa 7 机械臂评估所提出的架构，这是基于采样的规划研究中的标准平台 \cite{karaman2011sampling}。为了严格符合最先进的碰撞检查标准，我们采用 cuRobo 库~\\cite{sundaralingam2023curobo} 提供的优化\textbf{基于球体的表示}。在这个模型中，每个运动学连杆的几何形状由一组球体近似（平均每个连杆 3 个球体），导致跟踪点比基准连杆级预测器增加了 3 倍。我们在具有不同杂乱程度的环境中生成 1,000 个随机规划问题，分为五个难度组 (\textbf{G1--G5})，范围从稀疏到高度杂乱。

\noindent \textbf{对比基准:} 我们比较了三种配置以及一个理论下界：
\begin{enumerate}
    \item \textbf{基准:} 没有碰撞预测的标准加速器，执行所有几何检查。
    \item \textbf{COPU (现有工作)~\\cite{shah2024collision}:} 使用连杆中心哈希的最先进预测器。
    \item \textbf{S-COPU (本文提出):} 我们带有推测调度的球体级预测器。
    \item \textbf{Oracle:} 具有完美知识的理想预测器，用作理论参考。
\end{enumerate}

\noindent \textbf{评估平台:} 我们开发了一个自定义的周期精确架构模拟器来模拟第~
ef{sec:method} 节中描述的流水线阶段。对于 COPU 和 S-COPU，CHT 大小严格限制为 4KB，以在相同的内存预算下评估算法效率。

\subsection{预测质量与设计方面的评估}
\label{subsec:pred_quality}

我们在不同的障碍物密度和预测阈值 ($S$) 下，评估 S-COPU 与连杆级基准相比的预测性能和设计敏感性。

\begin{figure}[t]
    \centering
    \begin{minipage}{\linewidth}
        \centering
        \includegraphics[width=0.95\linewidth]{figs/fig_link_sphere_metrics_dens6.png}
        \centerline{\footnotesize (a) 密度 = 6}
    \end{minipage}
    \vspace{0.5em}
    \begin{minipage}{\linewidth}
        \centering
        \includegraphics[width=0.95\linewidth]{figs/fig_link_sphere_metrics_dens9.png}
        \centerline{\footnotesize (b) 密度 = 9}
    \end{minipage}
    \vspace{0.5em}
    \begin{minipage}{\linewidth}
        \centering
        \includegraphics[width=0.95\linewidth]{figs/fig_link_sphere_metrics_dens12.png}
        \centerline{\footnotesize (c) 密度 = 12}
    \end{minipage}
    \caption{在不同障碍物密度下，基于连杆和基于球体的预测器之间的预测指标（精度、召回率、成本）比较。}
    \label{fig:algo_perf}
\end{figure}

\noindent \textbf{1) 指标与密度扩展:} 
图~
ef{fig:algo_perf} 展示了指标的全面扫描。随着障碍物密度的增加（a 到 c），基于连杆的预测器（阴影条）的计算成本（绿色）急剧增加，表明无法有效过滤误报。具体而言，在密度 12 且 $S=1$ 时，基于连杆的方法产生了 55.9% 的高计算成本，而 S-COPU 将其大幅降低至 25.2%。此外，虽然基于连杆的召回率下降到 95.8%，但 S-COPU 保持了 99.4% 的强劲安全裕度。这证实了球体级粒度对于杂乱环境中的稳健扩展至关重要。

\noindent \textbf{2) 预测阈值 ($S$):}
阈值 $S$ 调节推测调度器的积极程度。如图~
ef{fig:algo_perf} 所示，增加 $S$（更保守）会提高精度（蓝色），但会略微降低召回率（橙色）。例如，在密度 12 时，S-COPU 的精度从 86.9% ($S=0$) 提高到 92.9% ($S=2$)。
为了平衡安全性和效率，我们选择 $S=1$ 作为操作点。在 $S=1$ 时，S-COPU 实现了一个有利的权衡：它保留了高召回率 ($>$99%) 以确保有效的碰撞警报，同时保持计算成本显着低于基准。

\begin{figure}[t]
    \centering
    \includegraphics[width=0.95\linewidth]{figs/fig_fixed_S_U.png}
    \caption{更新频率 ($U$) 和阈值 ($S$) 对预测性能（召回率、成本和精度）的影响。}
    \label{fig:u_impact}
\end{figure}

\noindent \textbf{3) 更新频率 ($U$):}
我们进一步研究了 CHT 更新频率 $U$ 的影响，以优化带宽使用。图~
ef{fig:u_impact} 说明了各种 $S$ 和 $U$ 组合的性能权衡。
理想情况下，我们的目标是最小化 $U$ 以节省 SRAM 带宽。结果表明 S-COPU 对减少更新具有高度的鲁棒性。当更新频率从 $U=1/2$（在 $S=1$ 时）降低到 $U=1/8$（在 $S=4$ 时），计算成本几乎保持不变 ($\approx$16.0%)。这验证了 S-COPU 可以在带宽受限的机制 ($U=1/8$) 中有效运行，而不会牺牲安全性或性能。

\subsection{运动规划加速}
\label{subsec:acceleration}

接下来，我们评估这些预测增益对整体运动规划流水线的影响，测量几何查询的减少量以及现实场景中的最终端到端延迟。

\noindent \textbf{1) CDQ 工作负载减少:} 
我们测量了五个难度级别 (G1--G5) 中执行的碰撞检测查询 (CDQ) 数量。如图~
ef{fig:real_perf}(a) 所示，在最苛刻的场景 (G5) 中，粗略的连杆级预测器需要基准工作负载的 \textbf{38.5\%}
。相比之下，S-COPU 将其进一步降低至 \textbf{28.9\%}
。这代表与最先进的 COPU 相比，相对减少了大约 \textbf{25\%}
，并缩小了 \textbf{66\%}
 的与 Oracle 极限 (24.0%) 的性能差距。

\noindent \textbf{2) 端到端加速:} 
图~
ef{fig:real_perf}(b) 比较了总执行周期，考虑了预测开销和几何检查节省。S-COPU 始终实现比基准更低的延迟。值得注意的是，随着环境变得更加复杂，性能优势\textbf{扩大}
，从稀疏场景 (G1) 中的 \textbf{8.0\%}
 增加到高杂乱场景 (G5) 中的 \textbf{14.9\%}
。
这种延迟减少对应于相对于连杆级基准大约 \textbf{1.18$\times$}
 的净加速。虽然细粒度预测引入了哈希计算的边际增加，但与几何相交测试所需的繁重算术相比，这些操作在计算上是廉价的。

\noindent \textbf{3) 资源效率:} 
至关重要的是，S-COPU 在不增加片上存储器需求（固定为 4KB）的情况下实现了这一性能增益。这证实了我们的空间哈希方案有效地将增加的球体坐标压缩到相同的存储空间中，使其成为一种高度节省面积的解决方案。

% --- Figure 6: Real-World Performance --- 
\begin{figure}[t]
    \centering
    % (a) CDQ Counts
    \begin{minipage}{\linewidth}
        \centering
        \includegraphics[width=0.9\linewidth]{figs/query_comparison_sphere_link.png}
        \centerline{\footnotesize (a) CDQ 工作负载减少}
    \end{minipage}
    \vspace{0.5em}
    % (b) End-to-End Cycles
    \begin{minipage}{\linewidth}
        \centering
        \includegraphics[width=0.9\linewidth]{figs/cycle_comparison_sphere_link.png}
        \centerline{\footnotesize (b) 端到端延迟周期}
    \end{minipage}
    \caption{运动规划加速结果。(a) 不同难度级别的碰撞检测查询 (CDQ) 减少。(b) 显示复杂环境中加速的端到端延迟比较。}
    \label{fig:real_perf}
\end{figure}

\subsection{差异分析}
\label{subsec:discrepancy}

比较第~
ef{subsec:pred_quality} 节中的算法扩展与第~
ef{subsec:acceleration} 节中的系统级加速，揭示了明显的性能差异。虽然蒙特卡洛模拟预测计算成本低至 $\approx$19\% ，但\textbf{实际规划工作负载}的实现减少量低于第~
ef{sec:theory} 节中推导的理论上限。我们将此差异归因于现实世界规划的三个内在特征，这些特征违反了理想的伯努利假设：

\begin{itemize}
    \item \textbf{边界区域的采样偏差:} 运动规划器主动探索障碍物边界附近的狭窄通道以优化轨迹。在这些“险些碰撞”区域，空间离散化导致模糊的哈希映射，与全局平均值相比降低了有效精度。
    \item \textbf{安全查询的成本不对称:} 在安全轨迹中，必须验证所有潜在的碰撞（包括假阳性），从而稀释了预测带来的增益。
    \item \textbf{空间相关性:} 如前所述，刚体约束导致假阳性成群出现，而不是作为孤立事件出现，从而降低了查询序列的有效熵。
\end{itemize}

\subsection{硬件开销分析}
\label{subsec:overhead}

虽然完整的 RTL 实现超出了本信的范围，但我们通过预测~\\cite{shah2023energy} 和 \cite{shah2024collision} 中报告的基准架构实现的综合数据（TSMC 45nm 工艺）来进行定量开销分析。

\noindent \textbf{1) 面积开销 (可忽略):}
根据~\\cite{shah2023energy} 中的综合结果，碰撞检测加速器的硬件面积由 CDU 内的交叉单元（每个单元约 $0.25 mm^2$）主导，这些单元严重依赖复杂的定点乘法器。相比之下，基准预测逻辑产生的面积开销不到 2\%~\\cite{shah2024collision}。
在 S-COPU 中，额外的面积来自两个来源：重新定位的\textbf{球体生成单元}和向量化的\textbf{碰撞预测器} ($P=4$)。
由于球体生成涉及相对于连杆坐标系的简单偏移算术（不同于 OBB 生成中的繁重矩阵乘法），并且预测器完全依赖于按位异或/移位操作（算法~
ef{alg:scopu_flow}），因此它们的组合逻辑面积明显低于计算密集型 CDU。因此，我们估计总逻辑面积开销相对于总加速器面积保持在 \textbf{3\% 以下}
，同时继承相同的 4KB CHT 内存占用。

\noindent \textbf{2) 功率效率 (正权衡):}
我们通过对比每种操作类型的能源成本来分析功率效率。由于繁重的算术逻辑，几何相交测试非常耗电（每个流水线单元 $>30mW$~\\cite{shah2023energy}）。相反，碰撞预测逻辑仅占基准总能耗的 $\approx 1\%$~\\cite{shah2024collision}。
虽然 S-COPU 增加了预测阶段的有效占空比（使用 $P=4$ 个并行单元处理每个连杆 $K$ 个球体），但这种增加主要涉及低能耗整数切换。这种开销被 \textbf{CDQ 减少 25\%}
（第~
ef{subsec:acceleration} 节）带来的节能所大大抵消，有效地通过廉价的整数运算来避免昂贵的几何计算。
% =============section 5 Conclusion==================
\section{结论}
\label{sec:conclusion}

在这封信中，我们确定并解决了现有硬件加速碰撞预测器中关键的\textit{粒度不匹配}问题。我们证明，虽然连杆级预测对于简单的包围盒是有效的，但它无法捕捉多球体机器人模型的空间细微差别，导致在杂乱环境中出现过多的假阳性和涉及安全的假阴性。

为了弥补这一差距，我们提出了 \textbf{S-COPU}，一种球体级推测调度架构。通过将流水线反转为“先生成后预测”流程并利用并行空间哈希，S-COPU 将预测粒度与底层几何表示对齐。我们的架构模拟结果表明，与最先进的连杆级基准相比，S-COPU 在高杂乱场景中将昂贵的碰撞检测查询 (CDQ) 数量减少了约 \textbf{25\%}
，同时保持了超过 98% 的召回率。此外，我们证明，通过构造性空间混叠原理，这种细粒度精度是在仅有边际逻辑面积开销且片上存储器需求\textit{零}增加的情况下实现的。这项工作确立了细粒度推测作为实现复杂下一代机器人实时、安全运动规划的可扩展途径。


% 正文内容...

% ================= 参考文献 =================
% 方式一：使用 BibTeX (推荐)
\bibliographystyle{ieicetr}% IEICE 官方参考文献格式
\bibliography{references}% 你的 .bib 文件名 (不带后缀)

% 方式二：手动输入 (如果不使用 BibTeX)
% \begin{thebibliography}{99}% 99 表示最大条目数支持两位数 (即最多99条)
% \bibitem{}
% \end{thebibliography}

% ================= 作者简介 (Profile) =================
% 只有 Paper 类型需要，Letter 类型通常不需要此部分
%\profile{姓名}{个人简介文本...} % 带照片的简介，需要上传同名的图片文件
%\profile*{姓名}{个人简介文本...}% 不带照片的简介

\end{document}