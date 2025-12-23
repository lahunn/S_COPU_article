# 专利申请交底书

# 基本信息

1)  **发明名称**：一种基于球体级推测调度（Sphere-Level Speculative Scheduling）的运动规划硬件加速方法及装置
2)  **发明人**：黄凯，兰珲，熊东亮，蒋小文
3)  **撰写完成日期**：2025年12月16日
4)  联系方式（电话）：19883146904
5)  Email：yunbai@zju.edu.cn

# 中英对照表

| 英文缩写 | 全称 | 中文 |
| :--- | :--- | :--- |
| **S-COPU** | Sphere-Level Speculative Scheduling | 球体级推测调度 |
| **MP** | Motion Planning | 运动规划 |
| **CD** | Collision Detection | 碰撞检测 |
| **OBB** | Oriented Bounding Box | 有向包围盒 |
| **CHT** | Collision History Table | 碰撞历史表 |
| **CDQ** | Collision Detection Query | 碰撞检测查询 |
| **CDU** | Collision Detection Unit | 碰撞检测单元 |
| **MSB** | Most Significant Bit | 最高有效位 |
| **DOF** | Degrees of Freedom | 自由度 |

# 技术信息

## 摘要

本发明提供了一种基于球体级推测调度（Sphere-Level Speculative Scheduling, S-COPU）的运动规划硬件加速方法及装置。针对现有硬件加速器中“连杆级”预测与现代运动规划器中“球体级”建模之间存在的粒度不匹配（Granularity Mismatch）问题，本发明提出了一种“先生成后预测”（Generate-then-Predict）的新型流水线架构。
本发明的主要创新点在于：1）将几何生成阶段前置，利用空间哈希技术对每个球体进行细粒度的碰撞预测；2）设计了并行的哈希计算单元和推测式调度分发器，在不增加片上存储开销的前提下，大幅减少了昂贵的几何相交测试次数，从而显著降低了高复杂环境下的运动规划延迟。

## 背景技术
### **运动规划中的碰撞检测瓶颈**
运动规划是自主机器人在动态环境中运行的基础能力，支持从工业装配到人机协作等多种任务 。在基于采样的规划算法（如RRT*和PRM）中，为了寻找可行路径，需要对大量的机器人姿态进行验证 。碰撞检测（Collision Detection, CD）通常是计算量最大、最耗时的环节，据研究表明，它通常占据整个规划时间开销的90%以上 。因此，解决碰撞检测的延迟问题对于实现实时运动规划至关重要。
### **基于多球体的机器人建模趋势**
为了确保安全性并实现高效的距离查询，现代运动规划框架（例如NVIDIA的cuRobo）越来越多地采用基于球体的建模方式（Sphere-based modeling） 。在这种建模方式中，复杂的机器人连杆（Link）不再由定向包围盒（OBB）表示，而是由一组近似的多球体（Multi-sphere）表示 。相比于复杂的OBB几何运算，球体具有旋转不变性，且球体间的相交测试计算更为简单高效。
### **现有的硬件加速技术及COPU架构**
为了应对碰撞检测的计算挑战，业界开始转向专用硬件加速器 。早期的硬件加速器主要针对简单的几何形状或图搜索阶段 。目前最先进的碰撞预测器是Shah和Aamodt提出的COPU（Collision Prediction Unit）架构 。 COPU采用一种“先预测，后生成”（Predict-then-Generate）的流水线流程 。其核心机制是基于“连杆级”（Link-Level）的哈希索引：硬件计算机器人连杆几何中心的哈希值，并以此查询碰撞历史表（Collision History Table, CHT） 。只有当预测结果显示可能发生碰撞时，系统才会生成详细的包围体进行精确的相交测试 。
### **现有技术的局限性：粒度不匹配（Granularity Mismatch）**
尽管COPU在处理单体连杆时有效，但在应用于现代基于多球体的机器人模型时，存在严重的“粒度不匹配”问题，具体表现在以下几个方面：

连杆中心无法代表空间分布（Spatial Discrepancy）： 机器人的连杆通常较长，其几何中心往往远离构成该连杆的具体球体 。连杆内部的不同球体可能处于完全不同的碰撞状态（例如，连杆一端的球体发生碰撞，而另一端的球体是安全的，如附图1(b)所示） 。基于连杆中心的粗粒度预测会导致频繁的“假阴性”（False Negatives，即漏报风险）和“假阳性”（False Positives，即计算浪费） 。

旋转敏感性（Rotation Sensitivity）： OBB或连杆的碰撞状态高度依赖于方向，而基于连杆中心的哈希往往忽略了方向信息（如附图1(a)所示） 。相比之下，球体具有旋转不变性，但在COPU的“先预测”流程中，这一特性未被充分利用。

流水线结构的盲区： COPU采用“先预测，后生成”的流程，意味着预测器在做出调度决策时，无法获取连杆内部各个球体的精确空间坐标 。这种架构上的限制使得预测器只能依赖连杆中心进行模糊推测，无法利用更精细的球体坐标进行精确过滤。

综上所述，现有的硬件加速方案在面对高精度的多球体机器人模型时，由于预测粒度与检测粒度的不匹配，导致在复杂、高障碍物密度的环境中预测准确率（Precision）和召回率（Recall）下降，限制了整体运动规划性能的进一步提升 。
## **发明内容**

### **要解决的技术问题**
现有的针对机器人运动规划的硬件加速技术，特别是基于哈希的碰撞预测器（如COPU架构），在处理现代基于多球体（Multi-sphere）的机器人模型时，存在严重的“粒度不匹配”（Granularity Mismatch）问题 。

具体来说，现有的“先预测-后生成”（Predict-then-Generate）架构依赖于机器人连杆（Link）的几何中心进行哈希索引和碰撞预测 。然而，对于长条形或形状复杂的连杆，其几何中心往往远离构成该连杆的实际球体，无法准确代表连杆的空间分布 。这种基于中心的粗粒度预测忽略了球体的具体位置和旋转不变性，导致在障碍物密集的环境中出现大量的“假阴性”（安全隐患）和“假阳性”（计算浪费），严重限制了碰撞检测的召回率和精确度 。

因此，本发明要解决的核心技术问题是：如何消除碰撞预测与碰撞检测之间的粒度不匹配，在不增加片上存储开销的前提下，提高基于多球体模型的碰撞检测的预测准确率和系统吞吐量。

### **技术方案**
为解决上述问题，本发明提出了一种**球体级投机调度架构（S-COPU: Sphere-Level Speculative Scheduling Architecture）**及其硬件实现 。该方案通过重构预测流水线和引入细粒度调度策略，实现了预测粒度与几何表示的对齐。

本发明的具体技术方案包括以下几个核心方面：

**“生成-即-预测”（Generate-then-Predict）流水线架构**： 本发明颠覆了传统的“先预测-后生成”流程，提出将球体生成单元（Sphere Generation Unit）前置到预测阶段之前 。这一架构创新使得预测器在做出调度决策之前，能够直接获取连杆内每一个组成球体的精确世界坐标 。通过这种方式，系统能够基于球体的实际空间位置进行细粒度预测，从而规避了基于连杆中心预测所带来的方向模糊性和空间差异问题 。

**球体级细粒度空间哈希（Fine-Grained Sphere Hashing）**： 本发明采用球体中心坐标的最高有效位（MSBs）作为哈希键值，对碰撞历史表（CHT）进行索引 。与传统的连杆中心哈希不同，这种方法确保了预测索引直接反映了几何体的实际空间占用情况 。此外，利用空间哈希的特性，即使跟踪点数量显著增加（例如增加3倍），也能通过构造性空间混叠（Constructive Spatial Aliasing）将数据压缩在有限的片上存储空间（如4KB）内，而无需扩大存储容量 。

**投机性任务调度策略（Speculative Dispatching Strategy）**： 本发明设计了一种基于预测结果的投机调度器，将所有待检测的球体动态分配到两个不同优先级的队列中 ：
- QCOLL（高优先级队列）： 存放被预测为“潜在碰撞”的球体。调度器优先处理该队列中的任务，以最大化触发“提前退出”（Early Exit）机制的概率 。
- QNONCOLL（低优先级队列）： 存放被预测为“安全”的球体。该队列的任务通常被抑制，仅在特定条件（如队列满或当前查询无其他任务）下才会被分派进行验证 。

**并行化硬件预测引擎**： 为了应对从“连杆级”向“球体级”转变所带来的哈希查询频率增加（增加了K倍），本发明采用了向量化的预测引擎 。设计了一组并行哈希单元（例如P=8），利用位运算（XOR和移位）的低硬件开销特性，并行处理由运动学单元生成的爆发式球体坐标流，确保预测阶段不会成为流水线的瓶颈 。

好的，根据参考文件的格式，结合论文《S-COPU: Sphere-Level Speculative Scheduling for Hardware-Accelerated Motion Planning》的具体技术细节，以下是**详细实现方案**部分的撰写建议。

这一部分将分为**基于球体级投机调度的碰撞检测算法**和**专用硬件加速器实现**两个主要模块。

-----

### **详细实现方案**

#### **基于球体级投机调度的碰撞检测算法**

本发明的核心在于采用“生成-即-预测”（Generate-then-Predict）的流程，利用球体生成的精确坐标进行细粒度哈希预测，并通过投机调度策略优化检测顺序。算法主要流程如下：

```
ALGORITHM: Sphere_Level_Speculative_Collision_Detection

输入:
  - Robot_Pose: 机器人的当前关节角度配置。
  - Robot_Model: 机器人的运动学模型，包含每个连杆的球体（Spheres）定义。
  - CHT (Collision History Table): 存储历史碰撞信息的哈希表。

输出:
  - Is_Collision: 布尔值，表示当前姿态是否发生碰撞。

───────────────────────────────────────────────────────────────────────────────

// === 步骤 1: 球体生成 (Sphere Generation) ===
// 目标: 在预测之前，先通过正向运动学计算所有球体的世界坐标。
// 这一点与传统方法不同，传统方法通常只计算连杆中心。

All_Spheres_List = []
FOR EACH Link L IN Robot_Model:
    FOR EACH Sphere S IN L.spheres:
        // 计算球体中心在世界坐标系下的精确位置
        S.world_pos = Forward_Kinematics(S.local_pos, Robot_Pose)
        All_Spheres_List.add(S)
    END FOR
END FOR

// === 步骤 2: 并行哈希预测与投机分派 (Parallel Prediction & Speculative Dispatching) ===
// 目标: 对生成的每个球体进行哈希查询，并根据结果分派到不同优先级的队列。

Initialize Q_COLL (高优先级队列)
Initialize Q_NONCOLL (低优先级队列)

FOR EACH Sphere S IN All_Spheres_List (PARALLEL EXECUTION):
    // 2.1: 计算空间哈希索引
    // 使用球体坐标的最高有效位(MSBs)作为键值
    Hash_Index = Compute_Spatial_Hash(S.world_pos)
    
    // 2.2: 查询碰撞历史表
    Prediction_Bit = CHT.Query(Hash_Index)
    
    // 2.3: 根据预测结果分派到对应队列
    IF Prediction_Bit == 1 THEN
        Q_COLL.push(S)       // 预测为"潜在碰撞"
    ELSE
        Q_NONCOLL.push(S)    // 预测为"安全"
    END IF
END FOR

// === 步骤 3: 投机执行 (Speculative Execution) ===
// 目标: 优先执行高概率碰撞的任务，以实现快速退出(Early Exit)。

// 3.1: 首先处理高优先级队列 (Q_COLL)
WHILE Q_COLL is not empty:
    Sphere S = Q_COLL.pop()
    Is_Colliding = Exact_Collision_Check(S)
    
    // 如果发现真实碰撞，立即终止并返回，并更新CHT
    IF Is_Colliding IS TRUE:
        Update_CHT(S.hash_index, 1) // 确认该位置危险
        RETURN TRUE
    END IF
    
    // 如果预测错误(假阳性)，更新CHT(可选策略，视实现而定)
END WHILE

// 3.2: 处理低优先级队列 (Q_NONCOLL)
// 只有在Q_COLL处理完且未发现碰撞时，才验证被预测为安全的球体
// 此步骤是为了保证安全性(Safety Guarantee)，防止漏报
WHILE Q_NONCOLL is not empty:
    Sphere S = Q_NONCOLL.pop()
    Is_Colliding = Exact_Collision_Check(S)
    
    IF Is_Colliding IS TRUE:
        Update_CHT(S.hash_index, 1) // 修正错误的预测历史
        RETURN TRUE
    END IF
END WHILE

RETURN FALSE // 所有球体均安全

───────────────────────────────────────────────────────────────────────────────
```

#### **专用硬件加速器实现**

该加速器（S-COPU）通过重构流水线微架构来实现上述算法。

加速器包含以下几个协同工作的核心硬件模块：

1.  **球体生成单元 (Sphere Generation Unit)**
    位于流水线的最前端。它接收机器人的关节配置，利用正向运动学逻辑并行计算机器人模型中所有球体中心的世界坐标。与现有技术不同，该单元在预测之前就完成了坐标计算，从而为预测器提供了精确的空间信息 。

2.  **并行哈希预测引擎 (Parallel Hash Units)**
    为了应对球体数量增加带来的查询吞吐量压力（球体数量通常是连杆数量的3倍以上），本模块包含一组并行的哈希计算单元（例如 $P=8$）。每个单元执行基于异或（XOR）和移位操作的空间哈希函数，将球体坐标映射为CHT的索引地址 。

3.  **碰撞历史表 (Collision History Table, CHT)**
    一个片上SRAM存储器（例如4KB大小），用于存储空间的碰撞状态历史。它通过空间哈希机制进行寻址。尽管跟踪的点数增加，但由于利用了构造性空间混叠原理，无需增加存储器大小即可维持高效的过滤性能。

4.  **投机球体分派器 (Speculative Sphere Dispatcher)**
    这是硬件调度的核心逻辑控制单元。它根据预测引擎的输出（0或1），将球体任务动态路由到两个物理队列中：

      * **QCOLL (High Priority Queue)**：深度较小（如 $8 \times 6B$），存储预测为碰撞的球体 ID 和坐标 。
      * **QNONCOLL (Low Priority Queue)**：深度较大（如 $168 \times 6B$），存储预测为安全的球体。
        调度器严格执行优先级策略：只要 QCOLL 中有任务，就优先发送给后端的碰撞检测单元（CDU），以最大化触发早期退出的概率 。

5.  **碰撞检测单元阵列 (Collision Detection Units, CDUs)**
    负责执行最终的几何相交测试。由于球体生成单元已经预先计算了世界坐标，CDU 无需再进行运动学计算，直接进行球体与环境障碍物之间的距离检测，降低了单个查询的延迟。

6.  **查询更新单元 (Query Update Unit)**
    根据 CDUs 返回的真实检测结果，对 CHT 中的对应条目进行更新。如果在一个被预测为“安全”的位置检测到了碰撞，该单元会将对应哈希位的状态翻转，从而在后续的查询中实现自我校正。

#### **核心模块详解：投机球体分派器 (Speculative Sphere Dispatcher)**

投机分派器通过硬件逻辑实现了任务重排序。其工作逻辑如下：

  * **输入：** 球体坐标、球体ID、哈希预测位（Prediction Bit）。
  * **路由逻辑：**
      * 如果 `Prediction Bit == 1`，将任务写入 `QCOLL` FIFO。
      * 如果 `Prediction Bit == 0`，将任务写入 `QNONCOLL` FIFO。
  * **出队逻辑（发送给CDU）：**
      * **情况 A：** `QCOLL` 非空。 -\> 立即从 `QCOLL` 取出任务发送给 CDU。
      * **情况 B：** `QCOLL` 为空，但预测阶段尚未结束。 -\> 等待。
      * **情况 C：** `QCOLL` 为空，预测阶段已结束（所有球体都已预测完毕），且未发生提前退出。 -\> 开始从 `QNONCOLL` 取出任务发送给 CDU，直到队列清空或发现碰撞。
      * **特殊情况：** 如果 `QNONCOLL` 队列已满（即将溢出），为了防止流水线停顿，强制从 `QNONCOLL` 取出任务发送给 CDU。

这一机制确保了在绝大多数情况下，系统都在处理最可能发生碰撞的球体，从而将计算资源集中在“刀刃”上。
#### 关键模块图示说明

  * **[图1：现有技术与本发明流水线对比]**

![flow_baseline](D:\onedrive\各类资料\obsidian_note\Obsidian_note\科研前沿\机器人\科研实践\论文底稿\图片\flow_baseline.png)

 * *(a) Baseline (COPU)*: Robot Poses -\> Link Center -\> CHT -\> Predictor -\> Sphere Gen -\> CDUs

     ![flow_proposed](D:\onedrive\各类资料\obsidian_note\Obsidian_note\科研前沿\机器人\科研实践\论文底稿\图片\flow_proposed.png)

* *(b) Invention (S-COPU)*: Robot Poses -\> **Sphere Generation** -\> Sphere Center -\> CHT -\> Predictor -\> CDUs

  * **[图2：硬件微架构图]![architecture](D:\onedrive\各类资料\obsidian_note\Obsidian_note\科研前沿\机器人\科研实践\论文底稿\图片\architecture.png)**
### **有益效果**

与现有技术（特别是基于连杆中心的COPU）相比，本发明具有以下显著的有益效果：

1.  **预测精度大幅提升（High Precision & Recall）：**

      * 通过将预测粒度细化到球体级别，消除了旋转敏感性和空间差异性问题。实验表明，Recall率保持在89.1%至95.8%之间，且Precision显著高于现有技术，有效避免了假阴性和假阳性。

2.  **显著降低计算负载（Workload Reduction）：**

      * 得益于高精度的过滤，S-COPU大幅减少了送往精确检测单元的任务量。在障碍物密集（High-clutter）的环境下，相比现有技术减少了约 **25%** 的碰撞检测查询次数（CDQs）。

3.  **端到端延迟降低（Latency Speedup）：**

      * 减少计算量直接转化为速度的提升。在最复杂的场景下（G5难度），实现了 **14.9%** 的端到端延迟降低（约1.18倍加速）。

4.  **资源效率高（Resource Efficiency）：**

      * 尽管跟踪的几何点数量增加了（平均每个连杆3个球体），但利用空间哈希的“构造性混叠”（Constructive Spatial Aliasing）特性，本发明在 **不增加片上内存（维持4KB CHT）** 的前提下实现了上述性能提升。增加的只是少量的逻辑门（并行哈希单元），而非昂贵的SRAM。

# **参考资料**
1.  D. Shah and T.M. Aamodt, "Collision prediction for robotics accelerators," *MICRO*, 2024. 
2.   S. Murray et al., "Robot motion planning on a chip," *RSS*, 2016.
3.   B. Sundaralingam et al., "cuRobo: Parallelized collision-free robot motion generation," *arXiv*, 2023.

# 其他类似专利
1. 香港科技大学.复杂地形上的四足机器人实时最优路径规划:202211401719.7[P].2023-07-14.
2. 浙江大学.面向工业机器人路径规划的保守碰撞检测方法:202210276364.7[P].2022-07-12.
3. Intel Corporation.FPGA-BASED ACCELERATION USING OPENCL ON FCL IN ROBOT MOTION PLANNING:US 20210263501 A1[P].2021-08-26
4. Avci, Can H., Thomas A. Cote, Glen E. Collin, Vincent I. Morgan, Jason G. Skinder, and Nicolas G. Vachicouras. *Self-Calibrating Eye Tracker in a Head-Mounted Display*. U.S. Patent 11,829,119, issued December 26, 2023.