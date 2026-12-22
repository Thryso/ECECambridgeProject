```mermaid
flowchart TD
    %% 学术论文风格配色：白底、黑线、关键张量浅色填充以示区分
    classDef default fill:#ffffff,stroke:#000000,stroke-width:1px,color:#000000,font-family:Arial;
    classDef tensor fill:#f8f9fa,stroke:#000000,stroke-width:1px,stroke-dasharray: 2 2;
    classDef block fill:#ffffff,stroke:#333333,stroke-width:1.5px;
    
    %% 1. 输入层
    Input["Input Observation<br/>Shape: (3, 7, 7)<br/>Channels: Object, Color, State"]:::tensor
    
    %% 2. 自定义特征提取器 (model.py)
    subgraph Extractor ["Feature Extractor: MinigridCustomCNN"]
        direction TB
        Conv1["Conv2d (in=3, out=32, kernel=2, stride=1, padding=1)<br/>+ BatchNorm2d + ReLU"]
        T1["Feature Map<br/>Shape: (32, 8, 8)"]:::tensor
        
        Conv2["Conv2d (in=32, out=64, kernel=2, stride=1, padding=1)<br/>+ BatchNorm2d + ReLU"]
        T2["Feature Map<br/>Shape: (64, 9, 9)"]:::tensor
        
        Flatten["Flatten()"]
        T3["Vector<br/>Shape: (5184,)"]:::tensor
        
        FC1["Linear (in=5184, out=128)<br/>+ ReLU + Dropout(p=0.2)"]
        T4["Vector<br/>Shape: (128,)"]:::tensor
        
        FC2["Linear (in=128, out=64)<br/>+ ReLU"]
        Latent["Latent Features<br/>Shape: (64,)"]:::tensor
        
        Conv1 --> T1 --> Conv2 --> T2 --> Flatten --> T3 --> FC1 --> T4 --> FC2 --> Latent
    end
    
    %% 3. SB3 PPO 默认网络 (starter_p3.py 隐式调用)
    subgraph PPO ["Stable-Baselines3 Default Actor-Critic Heads"]
        direction LR
        subgraph Actor ["Actor (Policy Network)"]
            direction TB
            A1["Linear (64 -> 64) + Tanh"]
            A2["Linear (64 -> 64) + Tanh"]
            A3["Linear (64 -> 3)"]
            A1 --> A2 --> A3
        end
        
        subgraph Critic ["Critic (Value Network)"]
            direction TB
            C1["Linear (64 -> 64) + Tanh"]
            C2["Linear (64 -> 64) + Tanh"]
            C3["Linear (64 -> 1)"]
            C1 --> C2 --> C3
        end
    end
    
    %% 4. 最终输出层
    Action["Action Logits (3,)<br/>(Turn Left, Turn Right, Forward)"]:::tensor
    Value["State Value V(s) (1,)"]:::tensor
    
    %% 全局连接
    Input --> Conv1
    Latent --> A1
    Latent --> C1
    A3 --> Action
    C3 --> Value
    
    class Extractor,PPO block;
```