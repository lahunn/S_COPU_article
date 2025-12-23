专利申请技术交底书

1、技术信息

（一）所属技术领域
本发明涉及机器人运动规划及硬件加速技术领域，特别是涉及一种基于球体级推测调度（Sphere-Level Speculative Scheduling）的运动规划硬件加速方法及装置。

（二）背景技术（现有技术）
运动规划是自主机器人在动态环境中运行的基础能力，支持从工业装配到人机协作等多种任务。在基于采样的规划算法（如RRT*和PRM）中，为了寻找可行路径，需要对大量的机器人姿态进行验证。碰撞检测（Collision Detection, CD）通常是计算量最大、最耗时的环节，据研究表明，它通常占据整个规划时间开销的90%以上。因此，解决碰撞检测的延迟问题对于实现实时运动规划至关重要。

为了确保安全性并实现高效的距离查询，现代运动规划框架（例如NVIDIA的cuRobo）越来越多地采用基于球体的建模方式（Sphere-based modeling）。在这种建模方式中，复杂的机器人连杆（Link）不再由定向包围盒（OBB）表示，而是由一组近似的多球体（Multi-sphere）表示。相比于复杂的OBB几何运算，球体具有旋转不变性，且球体间的相交测试计算更为简单高效。

为了应对碰撞检测的计算挑战，业界开始转向专用硬件加速器。早期的硬件加速器主要针对简单的几何形状或图搜索阶段。目前最先进的碰撞预测器是Shah和Aamodt提出的COPU（Collision Prediction Unit）架构。COPU采用一种“先预测，后生成”（Predict-then-Generate）的流水线流程。其核心机制是基于“连杆级”（Link-Level）的哈希索引：硬件计算机器人连杆几何中心的哈希值，并以此查询碰撞历史表（Collision History Table, CHT）。只有当预测结果显示可能发生碰撞时，系统才会生成详细的包围体进行精确的相交测试。

尽管COPU在处理单体连杆时有效，但在应用于现代基于多球体的机器人模型时，存在严重的“粒度不匹配”（Granularity Mismatch）问题，具体表现在以下几个方面：
1. **连杆中心无法代表空间分布（Spatial Discrepancy）：** 机器人的连杆通常较长，其几何中心往往远离构成该连杆的具体球体。连杆内部的不同球体可能处于完全不同的碰撞状态（例如，连杆一端的球体发生碰撞，而另一端的球体是安全的）。基于连杆中心的粗粒度预测会导致频繁的“假阴性”（False Negatives，即漏报风险）和“假阳性”（False Positives，即计算浪费）。
2. **旋转敏感性（Rotation Sensitivity）：** OBB或连杆的碰撞状态高度依赖于方向，而基于连杆中心的哈希往往忽略了方向信息。相比之下，球体具有旋转不变性，但在COPU的“先预测”流程中，这一特性未被充分利用。
3. **流水线结构的盲区：** COPU采用“先预测，后生成”的流程，意味着预测器在做出调度决策时，无法获取连杆内部各个球体的精确空间坐标。这种架构上的限制使得预测器只能依赖连杆中心进行模糊推测，无法利用更精细的球体坐标进行精确过滤。

综上所述，现有的针对机器人运动规划的硬件加速技术，特别是基于哈希的碰撞预测器，在处理现代基于多球体（Multi-sphere）的机器人模型时，由于预测粒度与检测粒度的不匹配，导致在复杂、高障碍物密度的环境中预测准确率（Precision）和召回率（Recall）下降，限制了整体运动规划性能的进一步提升。本发明旨在解决这一核心技术问题，即如何消除碰撞预测与碰撞检测之间的粒度不匹配，在不增加片上存储开销的前提下，提高基于多球体模型的碰撞检测的预测准确率和系统吞吐量。

（三）发明内容
本发明提供一种基于球体级推测调度（Sphere-Level Speculative Scheduling）的运动规划硬件加速方法及装置，旨在解决现有技术中因预测粒度（连杆级）与检测粒度（球体级）不匹配导致的预测准确率低和计算浪费问题。本发明的核心技术方案包括：

1. **“先生成-后预测”的球体级流水线架构：**
   打破传统“先预测-后生成”的流程，在哈希预测前利用双层流水线（正运动学引擎+并行变换引擎）并行计算机器人所有球体的精确世界坐标。通过将预测粒度细化至“球体级”，直接利用球体坐标进行空间哈希，从根本上消除了因连杆中心代理导致的旋转敏感性和空间差异性问题，大幅提升预测的准确率（Precision）和召回率（Recall）。

2. **基于历史的推测性任务调度（Speculative Scheduling）：**
   设计了包含高优先级（QCOLL）和低优先级（QNONCOLL）的双队列分派机制。并行哈希引擎查询碰撞历史表（CHT）获取球体的历史碰撞状态，据此将球体动态路由至不同队列。硬件调度器严格优先处理高优先级队列中的任务，以实现对潜在碰撞的快速发现（Early Exit）；仅在高优先级队列为空时处理低优先级任务，以防止漏报（False Negatives）。

3. **动态反馈与自我校正机制：**
   建立从检测到预测的闭环更新路径。当在低优先级队列（即预测为安全）的任务中检测到真实碰撞时，查询更新单元立即修正碰撞历史表中的对应条目。这种机制利用时间局部性原理，使系统能够自适应环境变化，在不增加片上存储开销（维持小容量SRAM）的前提下，通过构造性空间混叠实现高效的碰撞过滤。

本发明带来的有益效果包括：
1. **高精度与高召回：** 实验表明，在复杂环境中Recall率保持在89%以上，有效避免了漏报风险。
2. **计算负载显著降低：** 高精度的过滤大幅减少了昂贵的精确几何测试次数（CDQs减少约25%）。
3. **加速效果显著：** 在高障碍物密度场景下，端到端延迟降低约15%（1.18倍加速）。
4. **资源效率高（Resource Efficiency）：** 尽管跟踪的几何点数量增加了，但利用空间哈希的“构造性混叠”特性，在不增加片上内存（维持4KB CHT）的前提下实现了性能提升。

（四）附图说明

![OBB_Sphere](D:\onedrive\各类资料\obsidian_note\Obsidian_note\科研前沿\机器人\科研实践\论文底稿\图片\OBB_Sphere.png)

图1 是现有技术中基于连杆中心的碰撞预测存在的旋转敏感性（Orientation Aliasing）的示意图；

![Granularity_Mismatch](D:\onedrive\各类资料\obsidian_note\Obsidian_note\科研前沿\机器人\科研实践\论文底稿\图片\Granularity_Mismatch.png)

图2 是现有技术中基于连杆中心的碰撞预测存在的空间差异性（Spatial Discrepancy）问题的示意图；

![flow_baseline](D:\onedrive\各类资料\obsidian_note\Obsidian_note\科研前沿\机器人\科研实践\论文底稿\图片\flow_baseline.png)

图3 是现有技术（COPU）中采用的“先预测-后生成”流水线示意图；

![flow_proposed](D:\onedrive\各类资料\obsidian_note\Obsidian_note\科研前沿\机器人\科研实践\论文底稿\图片\flow_proposed.png)

图4 是一种基于球体级推测调度的运动规划加速方法示意图

![architecture](D:\onedrive\各类资料\obsidian_note\Obsidian_note\科研前沿\机器人\科研实践\论文底稿\图片\architecture.png)

图5 是本发明实施例提供的基于球体级推测调度的运动规划硬件加速装置的整体架构框图；

![query_comparison_sphere_link](D:\onedrive\各类资料\obsidian_note\Obsidian_note\科研前沿\机器人\科研实践\论文底稿\图片\query_comparison_sphere_link.png)

图6 是本发明实施例在不同障碍物密度（G1-G5）环境下与现有技术相比减少碰撞检测查询次数（CDQ）的效果对比图；

![cycle_comparison_sphere_link](D:\onedrive\各类资料\obsidian_note\Obsidian_note\科研前沿\机器人\科研实践\论文底稿\图片\cycle_comparison_sphere_link.png)

图7 是本发明实施例在不同障碍物密度环境下与现有技术相比的端到端延迟加速效果对比图。

（五）具体实施方式
1、一种基于球体级推测调度的运动规划硬件加速方法
本实施例提供了一种改进的运动规划碰撞检测方法，采用了“先生成-后预测”（Generate-then-Predict）的流水线架构。如图4所示，该方法具体包括以下步骤：
(1) 球体生成（Sphere Generation）
与现有技术中仅计算连杆中心不同，本步骤在预测阶段之前执行。利用球体生成单元，根据输入的机器人关节角度配置（Robot Pose）和机器人运动学模型（包含每个连杆的球体定义），通过正向运动学并行计算机器人模型中所有球体的世界坐标（World Coordinates）。具体地，遍历机器人模型的每一个连杆（Link），对于连杆内的每一个球体（Sphere），将其局部坐标转换为世界坐标。由此生成一个包含所有球体精确位置的球体列表。

(2) 并行哈希预测与投机分派（Parallel Prediction & Speculative Dispatching）
对上一步中生成的每一个球体，并行执行哈希预测并进行分类分派。具体子步骤如下：
① 计算空间哈希索引：利用并行哈希预测引擎，读取球体的世界坐标。通过位提取与拼接（Bit Extraction & Concatenation）方式，选取球体中心坐标的特定位（如最高有效位MSBs）组合生成哈希索引（Hash Index）。
② 查询碰撞历史表：利用计算得到的哈希索引查询碰撞历史表（CHT）。CHT返回该空间位置的历史碰撞预测状态（Prediction Bit）。
③ 投机分派：根据预测状态将球体任务分发至不同优先级的队列：若预测状态为“1”（表示潜在碰撞），将该球体任务压入高优先级队列（QCOLL）；若预测状态为“0”（表示安全），将该球体任务压入低优先级队列（QNONCOLL）。

(3) 投机执行（Speculative Execution）
利用碰撞检测单元阵列（CDUs），基于“提前退出”（Early Exit）原则处理队列中的任务。
① 优先处理高优先级队列：只要高优先级队列（QCOLL）不为空，调度器即从该队列中取出球体任务，送入CDUs进行精确的几何相交测试。如果在测试中发现真实碰撞（True Positive），则判定当前机器人姿态发生碰撞，立即终止后续所有任务并返回“碰撞”结果。同时，利用查询更新单元将该位置在CHT中的状态确认为“1”。
② 次级处理低优先级队列：仅当高优先级队列为空，且未发生提前退出（即尚未检测到碰撞）时，调度器才处理低优先级队列（QNONCOLL）中的任务。这是为了防止“假阴性”（漏报）。如果在处理低优先级任务时检测到真实碰撞，说明之前的预测是错误的（预测为安全但实际碰撞）。此时，立即终止任务返回“碰撞”结果，并利用查询更新单元修正CHT，将对应哈希索引的状态位更新翻转为“1”，以实现自我校正。
③ 若两个队列清空后仍未检测到碰撞，则返回“无碰撞”结果。

2、一种基于球体级推测调度的运动规划硬件加速装置
如图5所示，本实施例提供了一种实现上述方法的硬件加速装置（S-COPU）。该装置主要包括以下核心模块：
(1) 球体生成单元（Sphere Generation Unit, SGU）
置于流水线前端，用于接收机器人的关节配置数据。该单元采用“宏观-微观”双层流水线（Dual-Level Pipeline）设计：
- 正运动学（FK）引擎：作为第一级流水线，采用深度流水线化的脉动阵列结构，负责实时计算各连杆的位姿矩阵。利用双缓冲（Ping-Pong Buffer）机制掩盖计算延迟。
- 并行变换引擎：作为第二级流水线，包含P=4个并行计算通道。该引擎读取Link查找表（LLUT）中存储的局部几何参数，结合FK引擎生成的位姿矩阵，单周期并行输出4个球体的世界坐标。
- 有效掩码（Valid Mask）机制：针对球体数量非对齐的情况，动态生成掩码信号，标记无效的计算通道（Bubble），下游模块可据此自动过滤无效数据。

(2) 并行哈希预测引擎（Parallel Hash Units）
连接至球体生成单元的输出端。为了匹配球体生成的高吞吐量，该引擎包含一组并行工作的哈希计算单元（例如P=4）。
- 空间网格化哈希：每个单元执行基于坐标位提取与拼接（Coordinate Bit Extraction & Concatenation）的硬件哈希。通过可配置的移位参数（cfg_shift）提取坐标的特定位段，将3D连续空间映射为离散的网格索引。
- 三维交错存储（3D Interleaving）利用网格索引的低位（LSB）生成Bank选择信号，高位生成行地址，实现对多体（Multi-Banked）CHT的无冲突并行访问。
- 比率预测逻辑：读取CHT中的碰撞计数器（Coll）和安全计数器（Non-Coll），执行比率比较，生成二值化的预测结果。

(3) 碰撞历史表（Collision History Table, CHT）
为一个片上存储器（例如4KB SRAM），用于存储离散化空间的碰撞历史状态。该表通过空间哈希机制寻址，利用构造性空间混叠原理，在有限的存储空间内压缩存储大量空间点的碰撞状态。

(4) 投机球体分派器（Speculative Sphere Dispatcher）
连接至并行哈希预测引擎和碰撞检测单元。该模块采用不对称路由（Asymmetric Routing）架构，包含两个物理FIFO队列：
- 高优先级队列（QCOLL）：深度适中（例如64 Entries × 10B），用于缓存被预测为“潜在碰撞”的球体任务。采用串行化写入逻辑，处理稀疏的碰撞风险。
- 低优先级队列（QNONCOLL）：深度较大（例如1024 Entries × 10B），用于缓存被预测为“安全”的球体任务。采用宽总线并行写入逻辑，单周期可吸纳4个安全球体，确保上游流水线不阻塞。
该分派器配置有出队仲裁逻辑：严格优先读取QCOLL中的任务发送给后端；并具备气泡过滤（Bubble Filtering）功能，自动剔除QNONCOLL中因并行打包产生的无效空隙。

(5) 碰撞检测单元阵列（Collision Detection Units, CDUs）
连接至投机球体分派器，包含多个并行的几何测试核心。用于接收球体任务并执行精确的球体-障碍物距离计算或相交测试。

(6) 查询更新单元（Query Update Unit）
连接在CDUs和CHT之间。用于接收CDUs的真实检测结果，并在检测结果与预测结果不一致（特别是预测安全但实际碰撞）时，对CHT中的对应条目进行写入更新。

2、其他有助于专利代理人理解本技术的资料

（一）中英对照表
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

（二）参考资料
1. D. Shah and T.M. Aamodt, "Collision prediction for robotics accelerators," *MICRO*, 2024.
2. S. Murray et al., "Robot motion planning on a chip," *RSS*, 2016.
3. B. Sundaralingam et al., "cuRobo: Parallelized collision-free robot motion generation," *arXiv*, 2023.

（三）其他类似专利
1. 香港科技大学.复杂地形上的四足机器人实时最优路径规划:202211401719.7[P].2023-07-14.
2. 浙江大学.面向工业机器人路径规划的保守碰撞检测方法:202210276364.7[P].2022-07-12.
3. Intel Corporation.FPGA-BASED ACCELERATION USING OPENCL ON FCL IN ROBOT MOTION PLANNING:US 20210263501 A1[P].2021-08-26
4. Avci, Can H., Thomas A. Cote, Glen E. Collin, Vincent I. Morgan, Jason G. Skinder, and Nicolas G. Vachicouras. *Self-Calibrating Eye Tracker in a Head-Mounted Display*. U.S. Patent 11,829,119, issued December 26, 2023.