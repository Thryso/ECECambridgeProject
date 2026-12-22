# Robot Navigation Final Report：结构讲解

这份报告一共 11 页，整体逻辑是：

> 问题是什么 → 系统怎么运行 → PPO 怎么训练 → 为什么选择 CustomCNN → 实验结果如何 → 有什么局限 → 如何复现

## 封面

标题是机器人避障与路径规划，直接标明：

- 使用 MiniGrid 环境；
- 采用 PPO；
- 最终特征提取器是 `MinigridCustomCNN`。

封面使用现有的 PPO 导航轨迹图，让读者一眼看出任务场景、动态障碍物、起点、终点和机器人路径。

## Executive Summary

这是整份报告的摘要。

最重要的内容放在开头的蓝色框中：

> 最终结果使用 MinigridCustomCNN。EnhancedMinigridCNN128d 只是尝试过的替代方案，因为实际实验中 CustomCNN 的效果更好，所以没有采用 EnhancedCNN 作为最终模型。

摘要还说明了：

- 项目使用 MiniGrid 动态障碍环境；
- PPO 直接输出左转、右转和前进；
- 六个基础任务全部通过；
- Random 和 Scripted 的可复现实验结果；
- 当前文件夹没有保存最终 PPO 模型和数值结果文件，因此报告没有虚构 PPO 成功率。

这一部分适合给老师快速了解项目结论。

## 1. Problem Definition and Engineering Objectives

这一部分介绍项目要解决的问题。

环境是：

- `MiniGrid-Dynamic-Obstacles-6x6-v0`；
- 机器人局部观察为 `7×7×3`；
- 场景中有墙、目标点和移动障碍物。

报告将评价指标分成四类：

- **Success**：是否到达目标；
- **Collision**：是否发生碰撞；
- **Freeze**：是否没有碰撞但直到超时也没到达；
- **Efficiency**：完成任务平均用了多少步。

这一节强调：只看碰撞率不够，因为机器人也可能不撞，但一直原地打转或游荡。

## 2. System Framework and Online Data Generation

这一部分介绍整个系统如何工作。

```text
MiniGrid observation
        ↓
MinigridCustomCNN
        ↓
PPO actor–critic
       ↙ ↘
   action  value
```

其中：

- Observation 是 `3×7×7`；
- CustomCNN 提取 64 维特征；
- Actor 输出三个动作的概率；
- Critic 输出状态价值 `V(s)`；
- 动作是左转、右转或前进。

这里也解释了实验数据来源：

> 没有下载现成数据集，数据由智能体与 MiniGrid 在线交互产生。

每一步都会产生：

```text
当前观察 → 动作 → 奖励 → 是否结束 → 下一观察
```

这些交互数据被 PPO 放入 rollout buffer 中用于训练。

## 3. Core Implementation

这一节说明项目代码完成了什么。

六个任务是：

1. 创建并包装 MiniGrid 环境；
2. 读取机器人正前方格子；
3. 实现 Scripted 控制器；
4. 区分 success、collision 和 freeze；
5. 将结果数量转换为比例；
6. 计算机器人到目标的曼哈顿距离。

报告记录了这六项在 `cadfs` 环境中全部通过。

### 3.1 Scripted baseline

Scripted policy 的规则是：

```python
if ahead is empty or goal:
    forward
else:
    turn left
```

它不会参与 PPO 动作生成，只作为比较基线。

## 4. Reward Design

这一部分介绍奖励函数。

代码支持两种训练奖励：

- MiniGrid 原始奖励；
- Shaped reward。

Shaped reward 包含：

```text
shaped reward
= MiniGrid reward
− 0.01 step penalty
+ 0.05 × distance improvement
```

其中：

- 每走一步扣 `0.01`，避免无效游荡和冻结；
- 靠近目标获得奖励；
- 远离目标受到惩罚。

报告还强调：

> Shaped reward 是训练辅助信号，不应该直接拿来作为最终评价指标。

正式评价应该看原始环境下的 success、collision、freeze 和平均步数。

## 5. PPO Training Configuration

这部分详细解释 PPO 如何训练。

主要参数是：

- 8 个并行环境；
- 每个环境收集 256 步；
- 每轮共收集 `8×256=2048` 条 transition；
- Batch size 为 256；
- 每个 epoch 有 `2048÷256=8` 个 mini-batch；
- PPO 默认重复训练 10 个 epoch；
- 因此每轮 rollout 大约有 `8×10=80` 次参数更新；
- Learning rate：`3×10⁻⁴`；
- Entropy coefficient：`0.01`；
- Seed：0；
- 默认训练步数：1,000,000。

这里的“训练 1,000,000 步”指的是所有并行环境累计产生约一百万条环境 transition，不是机器人只完成一个一百万步的 episode。

## 6. CNN Architecture Decision

这是报告的核心技术部分。

### 6.1 最终模型：MinigridCustomCNN

最终采用的网络结构是：

```text
Input: 3×7×7
↓
Conv2d: 3 → 32
BatchNorm + ReLU
↓
Conv2d: 32 → 64
BatchNorm + ReLU
↓
Flatten: 5184
↓
Linear: 5184 → 128
ReLU + Dropout(0.2)
↓
Linear: 128 → 64
ReLU
↓
64-dimensional features
```

它的特征提取器共有约 `680,800` 个可训练参数。

### 6.2 对照模型：EnhancedMinigridCNN128d

Enhanced 版本使用：

- 8→16→32 卷积通道；
- GroupNorm；
- LeakyReLU；
- Residual shortcut；
- 128 维特征输出。

其特征提取器约有 `216,832` 个参数。

虽然它有残差结构和 128 维输出，但实验结果表明：

> EnhancedCNN 并没有带来更好的最终导航效果，MinigridCustomCNN 的实际效果更好。

所以报告明确把：

- `MinigridCustomCNN` 标为 **Final**；
- `EnhancedMinigridCNN128d` 标为 **Alternative**。

这也是汇报中需要重点说明的模型选择结论。

## 7. Evaluation Methodology and Results

这一部分介绍实验怎么验证。

评价使用连续 200 个种子：

```text
1,000,000 ～ 1,000,199
```

当前代码重新运行得到：

| Policy | Success | Collision | Freeze | 平均步数 |
|---|---:|---:|---:|---:|
| Random | 0% | 100% | 0% | 7.4 |
| Scripted | 99.5% | 0% | 0.5% | 36.2 |

Random 很快撞到障碍物，因此平均步数很少，但这并不代表效率高。

Scripted 几乎总能成功，而且不碰撞，但平均需要 36.2 步。

PPO 一行没有填写具体比例，因为当前 `Project_Final` 中缺少：

- 最终 `ppo_starter.zip`；
- PPO 200 回合输出；
- 保存的结果表。

报告选择诚实标注“未保存”，没有根据单个动画推测 100% 成功。

### 7.1 PPO Trajectory Evidence

这一节分析现有的：

- `Figure_1.png`；
- `ppo_run.gif`。

轨迹图显示机器人能够：

- 从起点向目标移动；
- 避开当前动态障碍物；
- 在第 16 步到达目标附近。

不过报告明确说明：

> 一个成功动画只能证明该回合的导航行为，不能证明 200 回合成功率或整体安全性。

## 8. Training Diagnostics

这一部分解释 `loss_ploter.py` 记录的指标：

- Total loss；
- Policy-gradient loss；
- Value loss。

它们分别用于分析：

- PPO 整体优化是否稳定；
- Actor 策略更新情况；
- Critic 价值预测误差。

这里强调：

> Loss 是训练诊断指标，不是最终导航效果。

Loss 下降不代表机器人一定成功。最终仍然要看成功率、碰撞率、冻结率和平均步数。

当前文件夹没有保存最终的 `loss_curve.png`，所以报告只解释分析机制，没有虚构训练曲线。

## 9. Findings, Limitations, and Safety

这一部分总结项目发现：

- Random 几乎必然碰撞；
- Scripted 非常安全，但速度较慢；
- PPO 的意义应该是保持安全的同时提高效率；
- MinigridCustomCNN 最终效果优于 EnhancedCNN；
- 更复杂或维度更高的网络不一定更好。

目前的限制包括：

- 缺少最终 PPO 模型文件；
- 缺少完整 PPO 数值评估；
- 缺少最终 loss 曲线；
- 没有独立于神经网络的安全屏蔽器；
- 只验证了模拟环境。

报告建议未来加入独立安全层：

```text
PPO 提出动作
    ↓
检查前方是否有障碍物
    ↓
危险则拒绝 forward
    ↓
执行安全动作并记录干预次数
```

## 10. Reproducibility Guide

这一部分给出复现项目的命令：

```bash
conda run -n cadfs python verify.py
conda run -n cadfs python starter_p3.py --check
conda run -n cadfs python starter_p3.py --train --shaped_reward
conda run -n cadfs python starter_p3.py --run --episodes 200
```

报告特别注明：

> 复现最终模型时不要添加 `--enhanced_cnn`。

因为不加这个参数时，代码默认使用 `MinigridCustomCNN`。

这一节还介绍了各文件的作用：

- `starter_p3.py`：主程序；
- `model.py`：两个 CNN 结构；
- `loss_ploter.py`：loss 记录；
- `verify.py`：依赖验证；
- `ppo_run.gif`：PPO 动画。

## 11. Conclusion

结论再次强调：

- 项目已经完成完整的 MiniGrid 强化学习流程；
- 六个基础任务全部通过；
- 数据来自在线环境交互；
- 使用 PPO 完成动作学习；
- 最终模型是 `MinigridCustomCNN`；
- EnhancedCNN 只是对照尝试；
- 下一步应该补充最终模型、PPO 正式结果和 loss 文件。

## Appendix A

附录是给队友制作 PPT 和准备答辩使用的快速问答。

其中包括：

- 数据从哪里来；
- 机器人看到什么；
- PPO 输出什么；
- 最终 CNN 是哪一个；
- EnhancedCNN 是否最终使用；
- PPO 一轮怎样训练；
- Random 和 Scripted 结果；
- 当前还缺少哪些证据。

## 汇报时的三句话总结

> 我们使用 MiniGrid 在线生成交互数据，并训练 PPO 直接输出左转、右转和前进。
>
> 我们比较了两种 CNN，最终 MinigridCustomCNN 的实际导航效果优于 EnhancedMinigridCNN128d，因此选为最终模型。
>
> 现有基线实验和轨迹验证了整个流程，但最终 PPO 模型文件和完整 200 回合数值还需要一并保存，才能完全复现最终性能。
