%% template for IEICE Transactions
%% v2.3 [2024/04/01]
% ================= 文档类型设置 =================
% 默认是普通论文 (paper)。根据你的投稿类型，取消下方对应行的注释。
% \documentclass[paper]{ieice}
%\documentclass[invited]{ieice}       % 邀请论文
%\documentclass[position]{ieice}      % 观点阐述
%\documentclass[survey]{ieice}        % 综述
%\documentclass[invitedsurvey]{ieice} % 邀请综述
%\documentclass[review]{ieice}        % 评论
%\documentclass[tutorial]{ieice}      % 教程
\documentclass[letter]{ieice}        % 快报 (Letter)
%\documentclass[brief]{ieice}         % 简报


% ================= 宏包设置 =================
%\usepackage[dvips]{graphicx}         % 如果使用 latex + dvips 编译，用此行
\usepackage{algorithm}
\usepackage{algpseudocode}
\usepackage[pdftex]{graphicx,xcolor} % 【常用】如果使用 pdflatex (如Overleaf默认) 编译，请取消此行注释，并注释掉下面一行
% \usepackage[dvipdfmx]{graphicx,xcolor}% 【默认】如果使用 uplatex 或 platex 编译 (日本常用环境)，保留此行

\usepackage[fleqn]{amsmath}  % 数学公式宏包，fleqn表示公式左对齐
\usepackage{newtxtext}       % 设置正文主要字体为 Times 风格
\usepackage[varg]{newtxmath} % 设置数学字体为 Times 风格，varg表示使用不同形状的 v, w 等字母

\setcounter{page}{1} % 设置起始页码，通常投稿时设为 1
%\breakauthorline{}% 用于在第 n 位作者后强制换行 (如果作者太多)

% ================= 论文基本信息 =================
\field{Engineering Sciences}         % 领域分类，例如：Engineering Sciences 等
%\SpecialIssue{} % 如果是特刊投稿，在此填写特刊名称
%\SpecialSection{}% 同上，如果是特别板块
%\theme{}        % 主题

\title{S-COPU: Sphere-Level Speculative Scheduling for Hardware-Accelerated Motion Planning}         % 【必填】论文标题
%\title[title for header]{title} % 如果标题太长，方括号内填写用于页眉显示的简短标题
%\titlenote{}    % 标题注释，例如“本文是xxx会议的扩展版本”


% ================= 作者列表 (IEICE 特有格式) =================
% 语法解释：
% \authorentry{姓名}{会员等级}{单位标签}[当前单位标签]\MembershipNumber{会员号}
% 会员等级代码：m (Member), sm (Senior Member), f (Fellow), n (Non-member, 非会员), s (Student Member)
% 单位标签：对应下方 \affiliate 命令中的标签
\authorlist{%
\authorentry{Hui Lan}{n}{zju}\MembershipNumber{} 
% 示例：第一作者张三，非会员(n)，属于单位aff1，无会员号
% \authorentry{name}{membership}{affiliate label}\MembershipNumber{}
% \authorentry{name}{membership}{affiliate label}[present affiliate label]\MembershipNumber{}
% \authorentry[e-mail address]{name}{membership}{affiliate label}\MembershipNumber{}
% \authorentry[e-mail address]{name}{membership}{affiliate label}[present affiliate label]\MembershipNumber{}
}

% ================= 作者单位 =================
% 标签 (affiliate label) 必须与上方 authorentry 中的一致
\affiliate[zju]{Zhejiang University} % 【必填】单位全称
%\paffiliate[present affiliate label]{Presently, } % 【选填】作者当前单位 (如果与完成论文时的单位不同)

% ================= 日期信息 =================
\received{2025}{12}{15} % 投稿日期 (由编辑部填写，初稿可乱填或留空)
\revised{2025}{12}{20}  % 修回日期 (同上)

%% <local definitions here>
% 在这里定义你自己的宏，例如 \newcommand{\R}{\mathbb{R}}
%% </local definitions here>

\begin{document}
\maketitle % 生成标题、作者栏

% ================= 摘要与关键词 =================
\begin{summary}
Collision detection remains a critical bottleneck in robotic motion planning. Existing hardware accelerators suffer from a \textit{granularity mismatch} when applied to modern multi-sphere robot models, leading to inefficient link-level predictions. We propose S-COPU, a sphere-level speculative scheduling architecture that aligns prediction granularity with geometric representation. By leveraging parallel spatial hashing and a ``generate-then-predict'' pipeline, S-COPU reduces expensive geometric queries by approximately 25\% and achieves a 14.9\% end-to-end latency reduction in high-clutter environments.
\end{summary}

\begin{keywords}
Motion planning, collision detection, hardware acceleration, spatial hashing, speculative scheduling
\end{keywords}

% ================= 正文部分 =================
% ================= Introduction =================
\section{Introduction}

Motion planning is a fundamental capability for autonomous robots operating in dynamic environments, enabling tasks ranging from industrial assembly to human-robot collaboration. However, collision detection (CD) remains the primary computational bottleneck, typically consuming over 90\% of the total planning time in sampling-based algorithms like RRT* and PRM~\cite{pan2012gpu,shah2023energy,karaman2011sampling}. To address this latency challenge, recent surveys highlighting the shift toward domain-specific architectures for robotics emphasize the critical need for energy-efficient hardware accelerators~\cite{xu2022toward,wan2022robotic}.

To ensure safety and enable efficient distance queries, modern motion planning frameworks (e.g., cuRobo~\cite{sundaralingam2023curobo}) increasingly adopt \textit{sphere-based modeling}, where complex robot links are approximated by \textbf{multi-sphere representations} rather than oriented bounding boxes (OBBs). While prior hardware accelerators like~\cite{murray2016robot} pioneered circuit-based collision checks, and more recent FPGA approaches addressed shortest path problems~\cite{esteves2024analysis}, they primarily focused on simple geometries or graph search phases. The state-of-the-art collision predictor, COPU~\cite{shah2024collision}, utilizes a hardware unit that hashes the \textit{geometric center of a link} into a collision history table (CHT).

However, this center-based hashing inherently discards orientation information, leading to a critical \textbf{granularity mismatch} when applied to modern sphere-based models. As illustrated in Fig.~\ref{fig:mismatch}(a), center-based prediction suffers from \textbf{Orientation Aliasing}: distinct ``safe'' and ``colliding'' states map to the exact same hash index because the link center remains static during rotation. Furthermore, Fig.~\ref{fig:mismatch}(b) exposes the \textbf{Spatial Discrepancy} problem. Since constituent spheres within a single link exhibit divergent collision states, a link-level predictor inevitably flags safe spheres as \textbf{False Positives (FP)}, leading to redundant geometric computations. Moreover, it may fail to detect collisions if the link center is predicted as safe while a distal sphere is in collision, resulting in safety-critical \textbf{False Negatives (FN)}. S-COPU resolves this by correctly identifying \textbf{True Negatives (TN)} at the sphere level, enabling precise speculative pruning of safe volumes.

% --- Figure 1: Mismatch Illustration ---
\begin{figure}[t]
    \centering
    % --- 子图 (a) Rotation Sensitivity ---
    \begin{minipage}{\linewidth} 
        \centering
        % 建议宽度稍微调大一点点，让文字更清楚
        \includegraphics[width=0.95\linewidth]{figs/OBB_Sphere.png} 
        \centerline{\footnotesize (a) Rotation Sensitivity (Orientation Aliasing)}
    \end{minipage}
    
    \vspace{0.8em} % 增加间距，避免拥挤
    
    % --- 子图 (b) Spatial Discrepancy ---
    \begin{minipage}{\linewidth}
        \centering
        \includegraphics[width=0.6\linewidth]{figs/Granularity_Mismatch.png}
        \centerline{\footnotesize (b) Spatial Discrepancy}
    \end{minipage}
    
    \vspace{0.5em}
    
    % --- Caption ---
    \caption{Illustration of Granularity Mismatch in Baseline Predictors. \newline
    (a) \textbf{Rotation Sensitivity:} Center-based hashing causes \textit{orientation aliasing}, where distinct physical states (Safe vs. Collision) map to the same hash index. \newline
    (b) \textbf{Spatial Discrepancy:} Link-level prediction misclassifies safe spheres as \textbf{False Positives (FP)} when a link is partially in collision. S-COPU identifies them as \textbf{True Negatives (TN)}, avoiding unnecessary checks.}}
    \label{fig:mismatch}
\end{figure}

In this letter, we propose \textbf{S-COPU}, a \textbf{Sphere-Level Speculative Scheduling} architecture to resolve this granularity mismatch. Unlike prior work that predicts collision at the coarse link level, our approach performs fine-grained prediction based on the exact spatial coordinates of individual spheres. We demonstrate that by aligning the prediction granularity with the detection granularity, we can significantly improve prediction recall and precision. Crucially, by leveraging the principle of constructive spatial hashing, our method accommodates the increased number of prediction points without expanding the on-chip memory size.

The main contributions of this work are summarized as follows:
\begin{itemize}
    \item We identify the granularity mismatch problem (orientation aliasing and spatial discrepancy) in existing collision prediction accelerators when handling sphere-based robot models.
    \item We propose a hardware architecture that integrates sphere-level hashing and speculative query scheduling, trading cheap SRAM bandwidth for a reduction in expensive geometric computations.
    \item Experimental results on a 7-DOF robot show that our approach reduces collision detection queries (CDQs) by approximately 25\% compared to the state-of-the-art link-level predictor~\cite{shah2024collision} in high-clutter environments.
\end{itemize}

% ================= Proposed Method =================
\section{Proposed Method}
\label{sec:method}

\subsection{System Overview}
\label{subsec:overview}

The baseline architecture, COPU~\cite{shah2024collision}, adopts a ``predict-then-generate'' pipeline to minimize computational overhead. As shown in Fig.~\ref{fig:flow}(a), the hardware first hashes the geometric center of a robot link to query the CHT. Only when a collision is predicted does the system generate the detailed bounding volumes for intersection testing. While effective for single-body links, it creates a critical blind spot for \textbf{sphere-based models} widely used in modern planners~\cite{sundaralingam2023curobo}. As a link's center often lies far from its constituent spheres, the baseline predictor suffers from low recall.

To address this, we propose \textbf{S-COPU (Sphere-based COPU)}, which restructures the acceleration pipeline into a ``generate-then-predict'' flow, as illustrated in Fig.~\ref{fig:flow}(b). Unlike the baseline, S-COPU moves the \textit{Sphere Generation Unit} to the front of the prediction stage. This architectural inversion allows the predictor to access the exact spatial coordinates of every constituent sphere within a link \textit{before} making scheduling decisions, effectively bypassing the orientation ambiguity inherent in link-center prediction. By aligning the prediction granularity with the underlying collision detection granularity, S-COPU enables the speculative pruning of individual spheres rather than entire links.

% [在此处插入 Figure 2 代码]
\begin{figure}[t]
    \centering
    % --- 子图 (a) Baseline Flow ---
    \begin{minipage}{\linewidth}
        \centering
        % 请准备一张名为 flow_baseline.pdf 的图片
        % 内容：Link Conf -> [Center Hash] -> CHT -> [Check] --(unsafe)--> [Sphere Gen] -> CDU
        \includegraphics[width=0.95\linewidth]{figs/flow_baseline.png}
        \centerline{\footnotesize (a) Baseline: Predict-then-Generate Flow}
    \end{minipage}
    
    \vspace{0.5em} 
    
    % --- 子图 (b) S-COPU Flow ---
    \begin{minipage}{\linewidth}
        \centering
        % 请准备一张名为 flow_proposed.pdf 的图片
        % 内容：Link Conf -> [Sphere Gen] -> Spheres -> [Parallel Hash] -> CHT -> [Check] --(unsafe)--> CDU
        \includegraphics[width=0.95\linewidth]{figs/flow_proposed.png}
        \centerline{\footnotesize (b) S-COPU: Generate-then-Predict Flow}
    \end{minipage}
    
    \caption{Comparison of prediction pipelines. (a) The baseline performs hashing \textit{before} geometry generation, relying on the link center. (b) S-COPU inverts the pipeline, generating sphere coordinates first to enable fine-grained prediction.}
    \label{fig:flow}
\end{figure}

\subsection{Sphere-Level Prediction Algorithm}
\label{subsec:algorithm}

To resolve the granularity mismatch, we adopt a sphere-centric speculative strategy. The detailed execution flow is formally defined in \textbf{Algorithm~\ref{alg:scopu_flow}}.

% --- 伪代码插入开始 ---
\begin{algorithm}[t]
\caption{Sphere-Level Speculative Collision Detection}
\label{alg:scopu_flow}
\begin{algorithmic}[1]
    \renewcommand{\algorithmicrequire}{\textbf{Input:}}
    \renewcommand{\algorithmicensure}{\textbf{Output:}}
    
    \Require Robot Configuration $q$, $CHT$, Threshold $S$
    \Ensure Collision Status (True/False)

    \State \textit{// Phase 1: Sphere Generation (Pre-computation)}
    \State $Spheres \leftarrow \text{ForwardKinematics}(q)$

    \State \textit{// Phase 2: Parallel Prediction}
    \ForAll{$s \in Spheres$} \Comment{Executed in parallel by $P$ predictors}
        \State $idx \leftarrow \text{Hash}(s.center)$ 
        \State $(C_{coll}, C_{safe}) \leftarrow CHT[idx]$
        
        \If{$C_{coll} > (C_{safe} \gg S)$}
            \State \textbf{Push} $s$ to $Q_{COLL}$ \Comment{High Priority Queue}
        \Else
            \State \textbf{Push} $s$ to $Q_{NONCOLL}$ \Comment{Low Priority Queue}
        \EndIf
    \EndFor

    \State \textit{// Phase 3: Speculative Execution (CDU)}
    \While{$Q_{COLL} \neq \emptyset \lor Q_{NONCOLL} \neq \emptyset$}
        \If{$Q_{COLL} \neq \emptyset$}
            \State $s_{target} \leftarrow \textbf{Pop } Q_{COLL}$
        \ElsIf{$Q_{NONCOLL} \text{ is Full } \lor \text{All Predictions Done}$}
            \State $s_{target} \leftarrow \textbf{Pop } Q_{NONCOLL}$
        \Else
            \State \textbf{Continue} \Comment{Wait for high-priority tasks}
        \EndIf

        \State $IsColliding \leftarrow \text{GeometricCheck}(s_{target}, Environment)$
        \State $\text{UpdateCHT}(s_{target}, IsColliding)$
        
        \If{$IsColliding$ is \textbf{True}}
            \State \Return \textbf{True}
        \EndIf
    \EndWhile
\State \Return \textbf{False}
\end{algorithmic}
\end{algorithm}
% --- 伪代码插入结束 ---

\noindent \textbf{Algorithm Overview:}
The workflow in Algorithm~\ref{alg:scopu_flow} inverts the conventional pipeline. Instead of relying on a static link center, we first generate exact world-frame coordinates for all constituent spheres (Phase 1). In Phase 2, we adapt the coordinate-based hashing~\cite{shah2024collision} to the sphere level by using the \textbf{most significant bits (MSBs)} of each sphere's center. This mapping ensures that the prediction index directly reflects the spatial occupancy of the geometry, enabling the dispatcher to sort spheres into priority queues ($Q_{COLL}$/$Q_{NONCOLL}$) based on their individual collision risks (Phase 3).

\noindent \textbf{Why Memory Does Not Explode:}
Critically, tracking significantly more points ($N_{spheres} \gg N_{links}$) does not necessitate a larger CHT. The memory footprint is determined strictly by the \textbf{spatial address range} (defined by the workspace volume and discretization precision $\Delta$) and the entry bit-width, regardless of the number of query points. As confirmed in Section~\ref{sec:results}, S-COPU maintains high accuracy within the baseline's 4KB budget, leveraging the fixed address space to accommodate fine-grained queries without resource expansion.

\subsection{Parallel Hardware Architecture}
\label{subsec:arch}

\begin{figure}[t]
    \centering
    \includegraphics[width=\linewidth]{figs/architecture.png}
    \caption{Hardware microarchitecture of S-COPU. The pipeline is restructured by moving the \textbf{Sphere Generation Unit} upstream (after OBB generation) to enable coordinate-based hashing. Additionally, the \textbf{Collision Predictor} is vectorized ($P=4$) to handle the increased throughput of sphere primitives.}
    \label{fig:arch}
\end{figure}

To implement the proposed sphere-level speculative scheduling, we redesigned the hardware pipeline as shown in Fig.~\ref{fig:arch}. Compared to the baseline architecture~\cite{shah2024collision}, S-COPU introduces two critical architectural modifications:

\noindent \textbf{1) Pipeline Reordering (Early Sphere Generation):}
In the baseline architecture, geometric primitives are generated lazily only after a collision is predicted or during the detection phase. In contrast, S-COPU restructures the pipeline by relocating the \textbf{Sphere Generation Unit} to immediately follow the OBB Generation Unit (Kinematics Engine). This architectural shift ensures that the world-frame coordinates of all constituent spheres are computed \textit{before} the prediction stage. This ``Early Generation'' strategy provides the Collision Predictor with the precise spatial data required for the fine-grained hashing (Algorithm~\ref{alg:scopu_flow}), enabling the system to filter tasks at the sphere level rather than the coarse link level.

\noindent \textbf{2) Vectorized Collision Predictors:}
The transition from link-level to sphere-level prediction increases the query frequency by a factor of $K$ (spheres per link). To prevent the prediction stage from becoming a bottleneck, we parallelize the prediction logic. S-COPU deploys a bank of $P$ \textbf{Parallel Collision Predictors} ($P=4$ in our implementation, empirically matched to the sphere generation throughput). Each predictor operates independently to process the stream of sphere coordinates, executing the hashing and table lookup in parallel. Since these predictors rely exclusively on lightweight integer arithmetic (as discussed in Section~\ref{subsec:overhead}), this 4-way parallelization incurs negligible area overhead while ensuring that the prediction throughput matches the burst rate of the upstream generation units.

% =========== sec 3 Theoretical Cost Analysis ============
\section{Theoretical Cost Analysis}
\label{sec:theory}

In this section, we formulate a mathematical model to quantify the expected computational cost of collision detection. This analysis aims to establish a theoretical upper bound for the efficiency gains achievable by speculative scheduling.

\subsection{Problem Formulation \& Assumptions}
\label{subsec:formulation}

We model the collision detection phase for a robot link as a search problem over a set of $N$ geometric primitives (spheres), denoted as $\mathcal{S} = \{s_1, s_2, \dots, s_N\}$. The detection process executes sequentially and follows an \textbf{Early Exit} policy: the process terminates immediately once the first colliding sphere is identified.

To make the derivation analytically tractable, we introduce the following statistical assumptions:
\begin{itemize}
    \item \textbf{Assumption 1 (Bernoulli Trials):} The collision state of each sphere is modeled as a Bernoulli random variable. Let $X_i \in \{0, 1\}$ denote the state of sphere $s_i$, where $X_i=1$ indicates a collision.
    \item \textbf{Assumption 2 (Independence):} We assume the collision events are independent and identically distributed (i.i.d.). That is, $P(X_i=1 | X_j=1) = P(X_i=1) = P$, where $P$ is the prior collision probability.
\end{itemize}
While real-world obstacles exhibit spatial correlation (violating Assumption 2), this idealized model provides a necessary baseline for evaluating algorithmic efficiency under maximum entropy conditions.

\subsection{Expectation of Geometric Queries}
\label{subsec:derivation}

We define the cost $K$ as the number of geometric queries executed before termination.

\noindent \textbf{1) Baseline (Random Scheduling):} Without prediction, spheres are checked in a random order. The probability that the process terminates exactly at the $k$-th step is $P(1-P)^{k-1}$. Summing over all possibilities, the expected cost $E_{base}$ is governed by the geometric distribution:
\begin{equation}
\label{eq:base}
    E_{base} = \sum_{k=1}^{N} k \cdot P(1-P)^{k-1} = \frac{1 - (1-P)^N}{P}
\end{equation}

\noindent \textbf{2) Speculative Scheduling (S-COPU):} Our method reorders the sequence based on a predictor with Precision $A$ and Recall $C$. The set $\mathcal{S}$ is partitioned into a high-priority queue $\mathcal{Q}_{coll}$ (predicted positive) and a low-priority queue $\mathcal{Q}_{noncoll}$ (predicted negative).
By applying the Law of Total Expectation on the size of $\mathcal{Q}_{coll}$, we derive the expected cost $E_{pred}$ as:
\begin{equation}
\label{eq:pred}
    E_{pred} = \frac{1 - (1 - CP)^N}{A} + \frac{(1 - CP)^N - (1-P)^N}{P_{rem}}
\end{equation}
where $P_{rem} = \frac{(1-C)P}{1-CP/A}$ is the conditional collision probability for spheres in $\mathcal{Q}_{noncoll}$.

\subsection{Model Validation}
\label{subsec:validation}

To verify the correctness of the derived expectation (Eq.~\ref{eq:pred}), we conducted extensive Monte Carlo simulations ($10^4$ trials) under the strict i.i.d. conditions defined in Assumption 1 and 2.

As illustrated in Fig.~\ref{fig:theory_val}, the simulation results align strictly with the theoretical curve across various precision levels. The maximum relative error between the theoretical formula and the numerical simulation is observed to be \textbf{less than 1.5\%}. This confirms the mathematical rigor of our derivation within the defined problem scope.

% --- 插入fig 4 验证图 ---
\begin{figure}[t]
    \centering
    \includegraphics[width=1.0\linewidth]{figs/analysis_simulation_vs_formula.png}
    \caption{Validation of the theoretical model (Eq.~\ref{eq:pred}, blue line) against Monte Carlo simulation (red squares). 
    Subplots (a)--(d) show the impact of varying $R$, $C$, $A$, and $N$ respectively, with remaining parameters fixed at baseline ($R=0.5, C=0.8, A=0.8, N=20$). 
    The average relative error is consistent below 0.7\%.}
    \label{fig:theory_val}
\end{figure}
% -------------------

% =================sec 4 Experimental Results===================
\section{Experimental Results}
\label{sec:results}

\subsection{Methodology}
\label{subsec:setup}

\noindent \textbf{Benchmarks:} We evaluate the proposed architecture using a 7-DOF KUKA LBR iiwa 7 robotic arm, a standard platform in sampling-based planning research \cite{karaman2011sampling}. To strictly align with state-of-the-art collision checking standards, we adopt the optimized \textbf{sphere-based representation} provided by the cuRobo library~\cite{sundaralingam2023curobo}. In this model, the geometry of each kinematic link is approximated by a set of spheres (averaging 3 spheres per link), resulting in a $3\times$ increase in tracking points compared to the baseline link-level predictor. We generate 1,000 random planning problems across environments with varying clutter levels, categorized into five difficulty groups (\textbf{G1--G5}), ranging from sparse to high-clutter.

\noindent \textbf{Baselines:} We compare three configurations alongside a theoretical lower bound:
\begin{enumerate}
    \item \textbf{Baseline:} A standard accelerator without collision prediction, executing all geometric checks.
    \item \textbf{COPU (Prior Work)~\cite{shah2024collision}:} The state-of-the-art predictor using link-center hashing.
    \item \textbf{S-COPU (Proposed):} Our sphere-level predictor with speculative dispatching.
    \item \textbf{Oracle:} An ideal predictor with perfect knowledge, used as a theoretical reference.
\end{enumerate}

\noindent \textbf{Evaluation Platform:} We developed a custom cycle-accurate architectural simulator to model the pipeline stages described in Section~\ref{sec:method}. The CHT size is strictly constrained to 4KB for both COPU and S-COPU to evaluate algorithmic efficiency under identical memory budgets.

\subsection{Evaluation of Prediction Quality}
\label{subsec:pred_quality}

We first evaluate the standalone performance of the collision predictor. This analysis focuses on statistical metrics and algorithmic computational costs, independent of the downstream collision detection units.

\noindent \textbf{1) Precision and Recall:} 
As shown in Fig.~\ref{fig:algo_perf}(a), S-COPU demonstrates superior classification performance across all clutter densities. By strictly aligning the prediction granularity with the geometric model, it maintains a robust recall ranging from \textbf{89.1\%} to \textbf{95.8\%}, consistently surpassing the link-level baseline. Simultaneously, it achieves significantly higher precision (peaking at 94.2\%). This confirms that S-COPU effectively minimizes false positives (which waste compute) without compromising safety (false negatives).

\noindent \textbf{2) Algorithmic Cost Scaling:} 
To validate robustness against environmental complexity, we performed Monte Carlo simulations over $10^4$ random configurations. Fig.~\ref{fig:algo_perf}(b) compares the relative computational cost of the hashing operations. As obstacle density increases from 3 to 12, S-COPU demonstrates superior scaling capabilities.While the \textbf{Link-based method} saturates at 28.1\% of the baseline cost, S-COPU reduces the relative computation to a mere \textbf{1.9\%} in the densest scenario. This indicates that fine-grained spatial hashing is algorithmically far more efficient at filtering free space in complex environments.

% --- Figure 5: Algorithmic Performance ---
\begin{figure}[t]
    \centering
    % --- 第一行：Precision 和 Recall 并排 ---
    % (a) Precision
    \begin{minipage}{0.49\linewidth}
        \centering
        \includegraphics[width=\linewidth]{figs/fig_obb_sphere_precision.png}
        \centerline{\footnotesize (a) Precision Comparison}
    \end{minipage}
    \hfill % 这里的 hfill 很重要，它会让两张图撑满一行并自动留白
    % (b) Recall
    \begin{minipage}{0.49\linewidth}
        \centering
        \includegraphics[width=\linewidth]{figs/fig_obb_sphere_recall.png}
        \centerline{\footnotesize (b) Recall Comparison}
    \end{minipage}
    
    \vspace{1.0em} % 上下两行之间的间距
    
    % --- 第二行：Cost 居中 ---
    % (c) Cost
    \begin{minipage}{0.6\linewidth} % 宽度保持 0.6 或 0.7 比较美观
        \centering
        \includegraphics[width=\linewidth]{figs/fig_obb_sphere_cost.png}
        \centerline{\footnotesize (c) Algorithmic Cost Profile (Monte Carlo)}
    \end{minipage}
    
    % --- Caption 说明 ---
    \caption{Evaluation of Prediction Design Aspects. 
    (a) and (b) demonstrate that S-COPU maintains high precision and recall (\textgreater89\%) across all densities. 
    (c) shows that S-COPU drastically reduces the relative computational cost to 1.9\% in dense environments, showing superior scaling compared to Link-based methods.}
    \label{fig:algo_perf}
\end{figure}

\subsection{Acceleration for Motion Planning}
\label{subsec:acceleration}

Next, we assess the impact of these prediction gains on the overall motion planning pipeline, measuring the reduction in geometric queries and the final end-to-end latency in realistic scenarios.

\noindent \textbf{1) CDQ Workload Reduction:} 
We measure the number of executed Collision Detection Queries (CDQs) across five difficulty levels (G1--G5). As shown in Fig.~\ref{fig:real_perf}(a), in the most demanding scenario (G5), the coarse Link-Level predictor requires \textbf{38.5\%} of the baseline workload. In contrast, S-COPU further reduces this to \textbf{28.9\%}. This represents a relative reduction of approximately \textbf{25\%} compared to the state-of-the-art COPU and closes \textbf{66\%} of the performance gap toward the Oracle limit (24.0\%).

\noindent \textbf{2) End-to-End Speedup:} 
Fig.~\ref{fig:real_perf}(b) compares the total execution cycles, accounting for both prediction overhead and geometric check savings. S-COPU consistently achieves lower latency than the baseline. Notably, the performance advantage \textbf{widens} as the environment becomes more complex, increasing from \textbf{8.0\%} in sparse scenes (G1) to \textbf{14.9\%} in high-clutter scenarios (G5). 
This latency reduction corresponds to a net speedup of approximately \textbf{1.18$\times$} over the link-level baseline. Although fine-grained prediction introduces a marginal increase in hash computations, these operations are computationally cheap compared to the heavy floating-point arithmetic required for geometric intersection tests.

\noindent \textbf{3) Resource Efficiency:} 
Crucially, S-COPU achieves this performance gain without increasing the on-chip memory requirement (fixed at 4KB). This confirms that our spatial hashing scheme effectively compresses the increased number of sphere coordinates into the same storage footprint, making it a highly area-efficient solution.

% --- Figure 6: Real-World Performance ---
\begin{figure}[t]
    \centering
    % (a) CDQ Counts
    \begin{minipage}{\linewidth}
        \centering
        \includegraphics[width=0.9\linewidth]{figs/query_comparison_sphere_link.png}
        \centerline{\footnotesize (a) CDQ Workload Reduction}
    \end{minipage}
    \vspace{0.5em}
    % (b) End-to-End Cycles
    \begin{minipage}{\linewidth}
        \centering
        \includegraphics[width=0.9\linewidth]{figs/cycle_comparison_sphere_link.png}
        \centerline{\footnotesize (b) End-to-End Latency Cycles}
    \end{minipage}
    \caption{Evaluation of Motion Planning Acceleration (G1--G5, where G5 denotes high clutter). (a) S-COPU reduces the number of geometric queries by $\approx$25\% compared to COPU in high clutter (G5). (b) This reduction translates into a net latency saving of 14.9\% (approx. 1.18$\times$ speedup) in the most complex environments.}
    \label{fig:real_perf}
\end{figure}

\subsection{Discrepancy Analysis}
\label{subsec:discrepancy}

Comparing the algorithmic scaling in Section~\ref{subsec:pred_quality} with the system-level acceleration in Section~\ref{subsec:acceleration} reveals a distinct performance divergence. While Monte Carlo simulations project a computational cost as low as $\approx$1.9\%, the realized reduction in \textbf{actual planning workload} falls short of the theoretical upper bound derived in Section~\ref{sec:theory}. We attribute this discrepancy to three intrinsic characteristics of real-world planning that violate the ideal Bernoulli assumptions:

\begin{itemize}
    \item \textbf{Sampling Bias in Boundary Regions:} Motion planners actively explore narrow passages near obstacle boundaries to optimize trajectories. In these ``near-miss'' regions, spatial discretization leads to ambiguous hash mappings, reducing the effective precision compared to the global average.
    \item \textbf{Cost Asymmetry of Safe Queries:} A valid motion plan consists predominantly of collision-free configurations. For a query to be declared ``safe,'' the system must verify every false positive flagged by the predictor. Consequently, the cumulative penalty of verifying false positives in safe queries partially offsets the speedup gained from fast collision detection.
    \item \textbf{Spatial Correlation:} As discussed, the rigid-body constraints cause false positives to appear in clusters rather than as isolated events, reducing the effective entropy of the query sequence.
\end{itemize}

\subsection{Hardware Overhead Analysis}
\label{subsec:overhead}

Although a full RTL implementation is outside the scope of this letter, we perform a quantitative overhead analysis by projecting synthesis data from the baseline architecture implementations reported in~\cite{shah2023energy} and \cite{shah2024collision} (TSMC 45nm technology).

\noindent \textbf{1) Area Overhead (Negligible):}
According to the synthesis results in~\cite{shah2023energy}, the hardware area of a collision detection accelerator is dominated by the Intersection Units within the CDUs (approx. $0.25 mm^2$ per unit), which rely heavily on complex fixed-point multipliers. In comparison, the baseline prediction logic incurs an area overhead of less than 2\%~\cite{shah2024collision}.
In S-COPU, the additional area stems from two sources: the relocated \textbf{Sphere Generation Unit} and the vectorized \textbf{Collision Predictors} ($P=4$).
Since sphere generation involves simple offset arithmetic relative to the link frame (unlike the heavy matrix multiplications in OBB generation), and the predictors rely exclusively on bitwise XOR/shift operations (Algorithm~\ref{alg:scopu_flow}), their combined logic density is significantly lower than that of the floating-point intensive CDUs. Consequently, we estimate the aggregate logic area overhead to remain \textbf{below 3\%} relative to the total accelerator area, while inheriting the identical 4KB CHT memory footprint.

\noindent \textbf{2) Power Efficiency (Positive Trade-off):}
We analyze power efficiency by contrasting the energy cost per operation type. Geometric intersection tests are power-hungry ($>30mW$ per pipelined unit~\cite{shah2023energy}) due to heavy arithmetic logic. Conversely, the collision prediction logic accounts for only $\approx 1\%$ of the total energy consumption in the baseline~\cite{shah2024collision}.
Although S-COPU increases the active duty cycle of the prediction stage (processing $K$ spheres per link with $P=4$ parallel units), this increase involves primarily low-energy integer switching. This overhead is vastly outweighed by the energy savings from the \textbf{25\% reduction in CDQs} (Section~\ref{subsec:acceleration}), effectively trading cheap integer operations to prevent expensive geometric computations.
% =============section 5 Conclusion==================
\section{Conclusion}
\label{sec:conclusion}

In this letter, we identified and addressed the critical \textit{granularity mismatch} problem in existing hardware-accelerated collision predictors. We demonstrated that while link-level prediction is efficient for simple bounding boxes, it fails to capture the spatial nuances of multi-sphere robot models, leading to excessive false positives and safety-critical false negatives in cluttered environments. 

To bridge this gap, we proposed \textbf{S-COPU}, a sphere-level speculative scheduling architecture. By inverting the pipeline to a ``generate-then-predict'' flow and leveraging parallel spatial hashing, S-COPU aligns the prediction granularity with the underlying geometric representation. Our architectural simulation results show that S-COPU reduces the volume of expensive collision detection queries (CDQs) by approximately \textbf{25\%} in high-clutter scenarios compared to the state-of-the-art link-level baseline, while maintaining a recall rate of over 89\%. Furthermore, we demonstrated that through the principle of constructive spatial aliasing, this fine-grained precision is achieved with only a marginal logic area overhead and \textit{zero} increase in on-chip memory requirements. This work establishes fine-grained speculation as a scalable pathway for enabling real-time, safe motion planning for complex next-generation robots.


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
