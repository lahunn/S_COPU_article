%#!latex
\documentclass[dvipdfmx,submit]{elex2024}%%submit option for submit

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

\title{S-COPU: sphere-level speculative scheduling for hardware-accelerated motion planning}         % 【必填】论文标题



% ================= 作者列表 =================
% ELEX 格式语法：\author{姓名}{单位标签}[邮箱]<会员号, ORCID>
% 注意：ELEX 模板不直接在 LaTeX 中区分会员等级(Member/Senior)，只需填写会员号。
\author{Hui Lan}{1}
\author{Dongliang Xiong}{1}[xiongdl@zju.edu.cn]
\author{Kai Huang}{1}<1386514>

% ================= 作者单位 =================
% 标签 (affiliate label) 必须与上方 authorentry 中的一致
\affiliate{1}{College of Integrated Circuits, Zhejiang University, Hangzhou, China}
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
Collision detection remains a critical bottleneck in robotic motion planning. Existing hardware accelerators suffer from \textit{orientation aliasing} and \textit{granularity mismatch} when applied to modern multi-sphere robot models, leading to inefficient link-level predictions. We propose S-COPU, a sphere-level speculative scheduling architecture that aligns prediction granularity with geometric representation. By leveraging parallel spatial hashing and a ``generate-then-predict'' pipeline, S-COPU reduces expensive geometric queries by approximately 25\% and achieves a 14.9\% end-to-end latency reduction in high-clutter environments.
\end{abstract}

\begin{keywords}
Motion planning, collision detection, hardware acceleration, spatial hashing, speculative scheduling
\end{keywords}

\begin{classification}
\classification{Integrated circuits (memory, logic, analog, RF, sensor)}
\end{classification}

% ================= 正文部分 =================
% ================= Introduction =================
\section{Introduction}

Motion planning is a fundamental capability for autonomous robots operating in dynamic environments, enabling tasks ranging from industrial assembly~\cite{onishi2008motion} to human-robot collaboration~\cite{spsd2023motion}. However, collision detection (CD) remains the primary computational bottleneck, typically consuming over 90\% of the total planning time in sampling-based algorithms like RRT* and PRM~\cite{pan2012gpu,shah2023energy,karaman2011sampling,gammell2020batch,qureshi2021motion,gammell2014informed,ericson2004real}. To address this latency challenge, recent surveys highlight the shift toward domain-specific architectures for robotics and emphasize the critical need for energy-efficient hardware accelerators~\cite{xu2022toward,wan2022robotic,murray2016microarchitecture,han2020dadu,lian2018dadu,yang2020dadu,bakhshalipour2022racod,jia2022omu,yeh2021accelerating}.

To ensure safety and enable efficient distance queries, modern motion planning frameworks (e.g., cuRobo~\cite{sundaralingam2023curobo}) increasingly adopt \textit{sphere-based modeling}, where complex robot links are approximated by \textbf{multi-sphere representations} rather than oriented bounding boxes (OBBs)~\cite{chang2010efficient,klosowski1998efficient}. While prior hardware accelerators like~\cite{murray2016robot} pioneered circuit-based collision checks, and more recent FPGA approaches addressed shortest path problems~\cite{esteves2024analysis}, they primarily focused on simple geometries or graph search phases. To further reduce the computational burden, prediction-based acceleration techniques have emerged, which exploit the spatial locality of obstacles to speculatively skip expensive geometric checks for likely-safe configurations~\cite{yu2021reducing,saha2024speculative,zhang2024hardware}. The state-of-the-art collision predictor, COPU~\cite{shah2024collision}, utilizes a hardware unit that hashes the \textit{geometric center of a link} into a collision history table (CHT) to look up historical collision states, thereby filtering out redundant queries.

% --- Figure 1: Mismatch Illustration --- 
\begin{figure}[t]
    \centering
    % --- 子图 (a) Rotation Sensitivity ---
    \begin{minipage}{\linewidth} 
        \centering
        % 建议宽度稍微调大一点点，让文字更清楚
        \includegraphics[width=0.85\linewidth]{figs/OBB_Sphere} 
        \centerline{\footnotesize (a) Orientation Aliasing}
    \end{minipage}
    
    \vspace{0.2em} % Reduced spacing
    
    % --- 子图 (b) Spatial Discrepancy ---
    \begin{minipage}{\linewidth}
        \centering
        \includegraphics[width=0.75\linewidth]{figs/Granularity_Mismatch}
        \centerline{\footnotesize (b) Granularity Mismatch}
    \end{minipage}
    
    \vspace{-0.5em}
    
    % --- Caption ---
    \caption{Illustration of prediction limitations. (a) Orientation aliasing causes ambiguous mappings. (b) Granularity mismatch leads to false positives.}
    \label{fig:mismatch}

\end{figure}

However, this link-based hashing inherently discards orientation information and introduces critical limitations when applied to modern sphere-based models. As illustrated in Fig.~\ref{fig:mismatch}(a), center-based prediction suffers from \textbf{Orientation Aliasing}: distinct ``safe'' and ``colliding'' states map to the exact same hash index because the link center remains static during rotation. Furthermore, Fig.~\ref{fig:mismatch}(b) exposes the \textbf{Granularity Mismatch} problem. Since constituent spheres within a single link exhibit divergent collision states, a coarse link-level predictor inevitably flags safe spheres as \textbf{False Positives (FP)}, leading to redundant geometric computations. Moreover, it may fail to detect collisions if the link center is predicted as safe while a distal sphere is in collision, resulting in safety-critical \textbf{False Negatives (FN)}. S-COPU resolves this by correctly identifying \textbf{True Negatives (TN)} at the sphere level, enabling precise speculative scheduling of geometric queries.

In this letter, we propose \textbf{S-COPU}, a \textbf{Sphere-Level Speculative Scheduling} architecture to resolve these limitations. Unlike prior work that predicts collision at the coarse link level, our approach performs fine-grained prediction based on the exact spatial coordinates of individual spheres. We demonstrate that by aligning the prediction granularity with the detection granularity, we can significantly improve prediction recall and precision. Crucially, by leveraging the \textit{spatial locality inherent in hashing}, our method accommodates the increased number of prediction points without expanding the on-chip memory size.

The main contributions of this work are summarized as follows:
\begin{itemize}
    \item We identify the orientation aliasing and granularity mismatch problems in existing collision prediction accelerators when handling sphere-based robot models.
    \item We propose a hardware architecture that integrates sphere-level hashing and speculative query scheduling, leveraging fine-grained prediction to achieve a significant reduction in expensive geometric computations.
    \item Experimental results on a 7-DOF robot show that our approach reduces collision detection queries (CDQs) by approximately 25\% compared to the state-of-the-art link-level predictor~\cite{shah2024collision} in high-clutter environments.
\end{itemize}

% ================= Proposed Method =================
\section{Proposed method}
\label{sec:method}

\subsection{System overview}
\label{subsec:overview}

% [在此处插入 Figure 2 代码] 
\begin{figure}[t]
    \centering
    % --- 子图 (a) Baseline Flow ---
    \begin{minipage}{\linewidth}
        \centering
        % 请准备一张名为 flow_baseline.pdf 的图片
        % 内容：Link Conf -> [Center Hash] -> CHT -> [Check] --(unsafe)--> [Sphere Gen] -> CDU
        \includegraphics[width=0.95\linewidth]{figs/flow_baseline}
        \centerline{\footnotesize (a) Baseline: Predict-then-Generate Flow}
    \end{minipage}
    
    \vspace{0.2em} 
    
    % --- 子图 (b) S-COPU Flow ---
    \begin{minipage}{\linewidth}
        \centering
        % 请准备一张名为 flow_proposed.pdf 的图片
        % 内容：Link Conf -> [Sphere Gen] -> Spheres -> [Parallel Hash] -> CHT -> [Check] --(unsafe)--> CDU
        \includegraphics[width=0.95\linewidth]{figs/flow_proposed}
        \centerline{\footnotesize (b) S-COPU: Generate-then-Predict Flow}
    \end{minipage}
    
    \vspace{-0.5em}
    \caption{Comparison of prediction pipelines. (a) Baseline predict-then-generate. (b) S-COPU generate-then-predict.}
    \label{fig:flow}

\end{figure}

The baseline architecture, COPU~\cite{shah2024collision}, adopts a ``predict-then-generate'' pipeline to minimize computational overhead. As shown in Fig.~\ref{fig:flow}(a), the hardware first hashes the geometric center of a robot link to query the CHT. Only when a collision is predicted does the system generate the detailed bounding volumes for intersection testing. While effective for single-body links, it creates a critical blind spot for \textbf{sphere-based models} widely used in modern planners~\cite{sundaralingam2023curobo}. By discarding orientation information (\textit{orientation aliasing}) and failing to capture the spatial distribution of spheres (\textit{granularity mismatch}), the baseline predictor suffers from low recall.

To address this, we propose \textbf{S-COPU (sphere-based COPU)}, which restructures the pipeline into a ``generate-then-predict'' flow (Fig.~\ref{fig:flow}(b)). Unlike the baseline, S-COPU moves the \textit{Sphere Generation Unit} to the front. This inversion allows access to exact sphere coordinates \textit{before} scheduling, bypassing link-center orientation ambiguity. By aligning prediction granularity with detection, S-COPU enables speculative scheduling of individual spheres.

\subsection{Sphere-level prediction algorithm}
\label{subsec:algorithm}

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
        \State $(C_{coll}, C_{noncoll}) \leftarrow CHT[idx]$
        \State $Q \leftarrow (C_{coll} > C_{noncoll} \cdot S) ? Q_{COLL} : Q_{NONCOLL}$
        \State \textbf{Push} $s$ to $Q$
    \EndFor
    
    \State \textit{// Phase 3: Speculative Execution (CDU)}
    \While{$Q_{COLL} \neq \emptyset \lor Q_{NONCOLL} \neq \emptyset$}
        \State $s_{target} \leftarrow \textbf{Pop } (Q_{COLL} \neq \emptyset ? Q_{COLL} : Q_{NONCOLL})$
    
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

To resolve these limitations, we adopt a sphere-centric speculative strategy. The detailed execution flow is formally defined in \textbf{Algorithm~\ref{alg:scopu_flow}}.

\noindent \textbf{Algorithm Overview:}
The workflow in Algorithm~\ref{alg:scopu_flow} inverts the conventional pipeline. Instead of relying on the link center, we first generate exact world-frame coordinates for all constituent spheres (Phase 1). In Phase 2, we adapt the coordinate hashing~\cite{shah2024collision} to the sphere level by using the \textbf{most significant bits (MSBs)} of each sphere's center. This mapping ensures that the prediction index directly reflects the spatial occupancy of the geometry, enabling the dispatcher to sort spheres into priority queues ($Q_{COLL}$/$Q_{NONCOLL}$) based on their individual collision risks (Phase 3).

\noindent \textbf{Constant Memory Footprint:}
Critically, tracking significantly more points ($N_{spheres} \gg N_{links}$) does not necessitate a larger CHT. The memory footprint is determined strictly by the \textbf{spatial address range} (defined by the workspace volume and discretization precision $\Delta$) and the entry bit-width, regardless of the number of query points. As confirmed in Section~\ref{sec:results}, S-COPU maintains high accuracy within the baseline's 4KB budget, leveraging the fixed address space to accommodate fine-grained queries without resource expansion.

\subsection{Parallel hardware architecture}
\label{subsec:arch}

\begin{figure}[t]
    \centering
    \includegraphics[width=0.95\linewidth]{figs/architecture.eps}
    \caption{Hardware microarchitecture of S-COPU featuring upstream sphere generation and vectorized collision predictors.}
    \label{fig:arch}
\end{figure}

To implement the proposed sphere-level speculative scheduling, we redesigned the hardware pipeline as shown in Fig.~\ref{fig:arch}. Compared to the baseline architecture~\cite{shah2024collision}, S-COPU introduces two critical architectural modifications:

\noindent \textbf{1) Pipeline Reordering (Early Sphere Generation):}
In the baseline architecture, geometric primitives are generated lazily only after a collision is predicted or during the detection phase. In contrast, S-COPU restructures the pipeline by relocating the \textbf{Sphere Generation Unit} to immediately follow the Forward Kinematics Engine. This architectural shift ensures that the world-frame coordinates of all constituent spheres are computed \textit{before} the prediction stage. This ``Early Generation'' strategy provides the Collision Predictor with the precise spatial data required for the fine-grained hashing (Algorithm~\ref{alg:scopu_flow}), enabling the system to filter tasks at the sphere level rather than the coarse link level.

\noindent \textbf{2) Vectorized Collision Predictors:}
The transition from link-level to sphere-level prediction increases the query frequency by a factor of $K$ (spheres per link). To prevent the prediction stage from becoming a bottleneck, we parallelize the prediction logic. S-COPU deploys a bank of $P$ \textbf{Parallel Collision Predictors} ($P=4$ in our implementation, empirically matched to the sphere generation throughput). Each predictor operates independently to process the stream of sphere coordinates, executing the hashing and table lookup in parallel. Since these predictors rely exclusively on lightweight integer arithmetic (as discussed in Section~\ref{subsec:overhead}), this 4-way parallelization incurs negligible area overhead while ensuring that the prediction throughput matches the burst rate of the upstream generation units.

% =========== sec 3 Theoretical Cost Analysis ============ 
\section{Theoretical cost analysis}
\label{sec:theory}

In this section, we formulate a mathematical model to quantify the expected computational cost of collision detection. This analysis aims to establish a theoretical upper bound for the efficiency gains achievable by speculative scheduling.

\subsection{Problem formulation and assumptions}
\label{subsec:formulation}

We model the collision detection phase as a global search problem over the total set of $N$ geometric primitives (spheres), denoted as $\mathcal{S} = \{s_1, s_2, \dots, s_N\}$. For the 7-DOF KUKA LBR iiwa robot used in this work, the model comprises $N=22$ spheres distributed across 7 links. The geometric check phase follows an \textbf{Early Exit} policy: the process terminates immediately once the first colliding sphere is identified.

To make the derivation analytically tractable, we introduce the following statistical assumptions:
\begin{itemize}
    \item \textbf{Assumption 1 (Bernoulli Trials):} The collision state of each sphere is modeled as a Bernoulli random variable. Let $X_i \in \{0, 1\}$ denote the state of sphere $s_i$, where $X_i=1$ indicates a collision.
    \item \textbf{Assumption 2 (Independence):} We assume the collision events are independent and identically distributed (i.i.d.). That is, $P(X_i=1 | X_j=1) = P(X_i=1) = P$, where $P$ is the prior collision probability.
\end{itemize}
While real-world obstacles exhibit spatial correlation (violating Assumption 2), this idealized model provides a necessary baseline for evaluating algorithmic efficiency under maximum entropy conditions.

\subsection{Expectation of geometric queries}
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

\subsection{Model validation}
\label{subsec:validation}

% --- 插入fig 4 验证图 ---
\begin{figure}[t]
    \centering
    \includegraphics[width=0.95\linewidth]{figs/analysis_simulation_vs_formula}
    \caption{Validation of the theoretical model against Monte Carlo simulations. Subplots (a)--(d) show the impact of varying probability $P$, recall $C$, precision $A$, and sphere count $N$, respectively.}
    \label{fig:theory_val}
\end{figure}
% -------------------

To verify Eq.~\ref{eq:pred}, we conducted Monte Carlo simulations ($10^4$ trials) under strict i.i.d. conditions. As shown in Fig.~\ref{fig:theory_val}, simulation results align strictly with the theoretical curve, with a maximum relative error \textbf{$<$1.5\%}. This confirms the mathematical rigor of our derivation within the defined scope.



% =================sec 4 Experimental Results===================
\section{Experimental results}
\label{sec:results}

\subsection{Methodology}
\label{subsec:setup}

\noindent \textbf{Benchmarks:} We evaluate the proposed architecture using a 7-DOF KUKA LBR iiwa 7 robotic arm, a standard platform in sampling-based planning research \cite{karaman2011sampling}. To strictly align with state-of-the-art collision checking standards, we adopt the optimized \textbf{sphere-based representation} provided by the cuRobo library~\cite{sundaralingam2023curobo}. In this model, the geometry of each kinematic link is approximated by a set of spheres (averaging 3 spheres per link), resulting in a $3\times$ increase in tracking points compared to the baseline link-level predictor. We generate 1,000 random planning problems across environments with varying clutter levels~\cite{coumans2021pybullet}, categorized into five difficulty groups (\textbf{G1--G5}), ranging from sparse to high-clutter.

\noindent \textbf{Baselines:} We compare four configurations: 1) \textbf{Baseline:} A standard accelerator without collision prediction; 2) \textbf{COPU (Prior Work)~\cite{shah2024collision}:} The state-of-the-art predictor using link-center hashing; 3) \textbf{S-COPU (Proposed):} Our sphere-level predictor; and 4) \textbf{Oracle:} An ideal predictor with perfect knowledge.

\noindent \textbf{Evaluation Platform:} We developed a custom cycle-accurate architectural simulator (CHT size constrained to 4KB).

\subsection{Evaluation of prediction quality and design aspects}
\label{subsec:pred_quality}

We evaluate the prediction performance and design sensitivity of S-COPU compared to the link-level baseline across varying obstacle densities and prediction thresholds ($S$).

\begin{figure}[t]
    \centering
    \begin{minipage}{\linewidth}
        \centering
        \includegraphics[width=0.95\linewidth]{figs/fig_precision_vs_S_multi_density}
        \centerline{\footnotesize (a) Precision}
    \end{minipage}
    \vspace{0.2em}
    \begin{minipage}{\linewidth}
        \centering
        \includegraphics[width=0.95\linewidth]{figs/fig_recall_vs_S_multi_density}
        \centerline{\footnotesize (b) Recall}
    \end{minipage}
    \vspace{0.2em}
    \begin{minipage}{\linewidth}
        \centering
        \includegraphics[width=0.95\linewidth]{figs/fig_computation_vs_S_multi_density}
        \centerline{\footnotesize (c) Computation Cost}
    \end{minipage}
    \vspace{-0.5em}
    \caption{Comparison of prediction metrics (Precision, Recall, Cost) between link-based and sphere-based predictors across varying obstacle densities.}
    \label{fig:algo_perf}
\end{figure}

\noindent \textbf{1) Metrics and Density Scaling:} 
Fig.~\ref{fig:algo_perf} presents a comprehensive sweep of metrics. As obstacle density increases, the link-based predictor fails to filter false positives effectively, maintaining a high Computational Cost compared to S-COPU (subplot (c)). Specifically, at Density 9 with $S=1$, the link-based method incurs a high computational cost of 65.6\%, whereas S-COPU drastically reduces this to 15.3\%. Furthermore, while the link-based recall drops to 90.3\%, S-COPU maintains a robust safety margin with 96.5\% recall. This confirms that sphere-level granularity is essential for robust scaling in cluttered environments.

\noindent \textbf{2) Prediction Threshold ($S$):}
The threshold $S$ regulates the aggressiveness of the speculative scheduler. As shown in Fig.~\ref{fig:algo_perf}, increasing $S$ (more conservative) improves Precision but slightly reduces Recall. For instance, at Density 9, S-COPU Precision improves from 82.1\% ($S=0$) to 90.1\% ($S=2$).
To balance safety and efficiency, we select $S=1$ as the operating point. At $S=1$, S-COPU achieves a favorable trade-off: it retains high recall ($>$96\%) to ensure valid collision alerts while keeping the computational cost significantly lower than the baseline.

\begin{figure}[t]
    \centering
    \includegraphics[width=0.95\linewidth]{figs/fig_fixed_S_U_dens6}
    \caption{Impact of update frequency ($U$) and threshold ($S$) on prediction performance (Recall, Cost, and Precision).}
    \label{fig:u_impact}
\end{figure}

\noindent \textbf{3) Update Frequency ($U$):}
We further investigate the impact of the CHT update frequency $U$ to optimize bandwidth usage. Fig.~\ref{fig:u_impact} illustrates the performance trade-offs for various $S$ and $U$ combinations.
Ideally, we aim to minimize $U$ to save SRAM bandwidth. The results indicate that S-COPU is highly robust to reduced updates. When lowering the update frequency from $U=1/2$ (at $S=1$) to $U=1/8$ (at $S=4$), the Computational Cost remains stable. This validates that S-COPU can effectively operate in a bandwidth-constrained regime ($U=1/8$) without compromising safety or performance.

\subsection{Acceleration for motion planning}
\label{subsec:acceleration}

Next, we assess the impact of these prediction gains on the overall motion planning pipeline, measuring the reduction in geometric queries and the final end-to-end latency in realistic scenarios.

% --- Figure 6: Real-World Performance --- 
\begin{figure}[t]
    \centering
    % (a) CDQ Counts
    \begin{minipage}{\linewidth}
        \centering
        \includegraphics[width=0.9\linewidth]{figs/query_comparison}
        \centerline{\footnotesize (a) CDQ Workload Reduction}
    \end{minipage}
    \vspace{0.2em}
    % (b) End-to-End Cycles
    \begin{minipage}{\linewidth}
        \centering
        \includegraphics[width=0.9\linewidth]{figs/cycle_comparison}
        \centerline{\footnotesize (b) End-to-End Latency Cycles}
    \end{minipage}
    \vspace{-0.5em}
    \caption{Motion planning acceleration results. (a) Reduction in collision detection queries (CDQs). (b) End-to-end latency comparison showing speedup.}
    \label{fig:real_perf}
\end{figure}

\noindent \textbf{1) CDQ Workload Reduction:} 
We measure Collision Detection Queries (CDQs) across five difficulty levels (G1--G5). As shown in Fig.~\ref{fig:real_perf}(a), in the most demanding scenario (G5), the link-level predictor requires 38.5\% of the baseline workload. S-COPU reduces this to 28.9\%. This constitutes a \textbf{$\sim$25\%} reduction over COPU, effectively bridging \textbf{66\%} of the gap to the Oracle limit (24.0\%).

\noindent \textbf{2) End-to-End Speedup:} 
Fig.~\ref{fig:real_perf}(b) compares the total execution cycles, accounting for both prediction overhead and geometric check savings. S-COPU consistently achieves lower latency than the baseline. Notably, the performance advantage \textbf{widens} as the environment becomes more complex, increasing from \textbf{8.0\%} in sparse scenes (G1) to \textbf{14.9\%} in high-clutter scenarios (G5). 
This latency reduction corresponds to a net speedup of approximately \textbf{1.18$\times$} over the link-level baseline. Although fine-grained prediction introduces a marginal increase in hash computations, these operations are computationally cheap compared to the heavy arithmetic required for geometric intersection tests.

\noindent \textbf{3) Resource Efficiency:} 
Crucially, S-COPU achieves this performance gain without increasing the on-chip memory requirement (fixed at 4KB). This confirms that our spatial hashing scheme effectively compresses the increased number of sphere coordinates into the same storage footprint, making it a highly area-efficient solution.



\subsection{Discrepancy analysis}
\label{subsec:discrepancy}

Comparing the algorithmic scaling in Section~\ref{subsec:pred_quality} with the system-level acceleration in Section~\ref{subsec:acceleration} reveals a distinct performance divergence. As observed in Section~\ref{subsec:pred_quality}, the sphere-based strategy reduces the computational cost to roughly a quarter of the link-based baseline (e.g., 15.3\% vs. 65.6\% at Density 9). However, the realized reduction in \textbf{actual planning workload} falls short of the theoretical upper bound derived in Section~\ref{sec:theory}. We attribute this discrepancy to three intrinsic characteristics of real-world planning that violate the ideal Bernoulli assumptions: \textit{1) Sampling Bias in Boundary Regions:} Motion planners actively explore narrow passages near obstacle boundaries where spatial discretization leads to ambiguous hash mappings. \textit{2) Cost Asymmetry of Safe Queries:} In safe trajectories, all potential collisions (including False Positives) must be verified, diluting the gain from prediction. \textit{3) Spatial Correlation:} Rigid-body constraints cause false positives to appear in clusters rather than as isolated events, reducing the effective entropy of the query sequence.

\subsection{Hardware overhead analysis}
\label{subsec:overhead}

Although a full RTL implementation is outside the scope of this letter, we estimate overhead by projecting synthesis data from baseline implementations~\cite{shah2023energy,shah2024collision} (TSMC 45nm~\cite{stine2007freepdk,guthaus2016openram}).

\noindent \textbf{1) Area Overhead (Negligible):}
According to the synthesis results in~\cite{shah2023energy}, the hardware area of a collision detection accelerator is dominated by the Intersection Units within the CDUs (approx. $0.25 mm^2$ per unit). In comparison, the baseline prediction logic incurs an area overhead of less than 2\%~\cite{shah2024collision}.
In S-COPU, additional area stems from the \textbf{Sphere Generation Unit} and vectorized \textbf{Collision Predictors} ($P=4$).
Since sphere generation uses basic vector transformations (unlike OBB matrix ops) and predictors use bitwise logic, their area is negligible compared to arithmetic-intensive CDUs. Consequently, we estimate the aggregate logic area overhead to remain \textbf{below 3\%}, while inheriting the identical 4KB CHT memory.

\noindent \textbf{2) Power Efficiency (Positive Trade-off):}
We analyze power efficiency by contrasting the energy cost per operation type. Geometric intersection tests are power-hungry ($>30mW$ per pipelined unit~\cite{shah2023energy}) due to heavy arithmetic logic. Conversely, the collision prediction logic accounts for only $\approx 1\%$ of the total energy consumption in the baseline~\cite{shah2024collision}.
Although S-COPU increases the active duty cycle of the prediction stage (processing $K$ spheres per link with $P=4$ parallel units), this increase involves primarily low-energy integer switching. This overhead is vastly outweighed by the energy savings from the \textbf{25\% reduction in CDQs} (Section~\ref{subsec:acceleration}), effectively trading cheap integer operations to prevent expensive geometric computations.
% =============section 5 Conclusion==================
\section{Conclusion}
\label{sec:conclusion}

In this letter, we address the critical \textit{orientation aliasing} and \textit{granularity mismatch} in existing hardware collision predictors. We demonstrate that while link-level prediction suits bounding boxes, it fails to capture the spatial nuances of multi-sphere models, leading to excessive false positives and safety-critical false negatives. 

To bridge this gap, we proposed \textbf{S-COPU}, a sphere-level speculative scheduling architecture. By inverting the pipeline to a ``generate-then-predict'' flow and leveraging parallel spatial hashing, S-COPU aligns the prediction granularity with the underlying geometric representation. Our architectural simulation results show that S-COPU reduces the volume of expensive collision detection queries (CDQs) by approximately \textbf{25\%} and achieves a \textbf{14.9\%} reduction in end-to-end latency in high-clutter scenarios compared to the state-of-the-art link-level baseline. Furthermore, we demonstrated that by exploiting the spatial locality inherent in the hashing scheme, this fine-grained precision is achieved with only a marginal logic area overhead and \textit{zero} increase in on-chip memory requirements. This work establishes fine-grained speculation as a scalable pathway for enabling real-time, safe motion planning for complex next-generation robots.
\newpage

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