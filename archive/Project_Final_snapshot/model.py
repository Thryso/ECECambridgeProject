import torch as th
import torch.nn as nn
from stable_baselines3.common.torch_layers import BaseFeaturesExtractor
import gymnasium as gym

class MinigridCustomCNN(BaseFeaturesExtractor):
    def __init__(self, observation_space: gym.Space, features_dim: int = 64):
        super().__init__(observation_space, features_dim)
        n_input_channels = observation_space.shape[0]
        
        # 自由定制你的卷积架构
        self.cnn = nn.Sequential(
            # 第一层卷积
            nn.Conv2d(n_input_channels, 32, kernel_size=2, stride=1, padding=1),
            nn.BatchNorm2d(32), # 添加批归一化加速收敛
            nn.ReLU(),
            
            # 第二层卷积
            nn.Conv2d(32, 64, kernel_size=2, stride=1, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(),
            
            # 展平层
            nn.Flatten(),
        )
        
        # 自动推导展平后的维度
        with th.no_grad():
            sample = th.as_tensor(observation_space.sample()[None]).float()
            n_flatten = self.cnn(sample).shape[1]
            
        # 自由定制你的线性映射部分
        self.linear = nn.Sequential(
            nn.Linear(n_flatten, 128),
            nn.ReLU(),
            nn.Dropout(p=0.2),
            nn.Linear(128, features_dim),
            nn.ReLU()
        )

    def forward(self, observations: th.Tensor) -> th.Tensor:
        # PPO 训练和评估时，SB3 的 model.learn() 和 model.predict() 
        # 会自动在底层帮你切换 model.train() 和 model.eval() 模式，
        # 所以这里的 Dropout 和 BatchNorm 会正常工作。
        return self.linear(self.cnn(observations))

class EnhancedMinigridCNN128d(BaseFeaturesExtractor):
    def __init__(self, observation_space: gym.Space, features_dim: int = 128):
        super().__init__(observation_space, features_dim)
        n_input_channels = observation_space.shape[0]

        # 1. 浅层：通道数降为 8
        self.conv1 = nn.Sequential(
            nn.Conv2d(n_input_channels, 8, kernel_size=3, stride=1, padding=1),
            nn.GroupNorm(2, 8),  # 调整 Group 数量为 2
            nn.LeakyReLU(0.1)
        )
        
        # 2. 中层：通道数降为 16
        self.conv2 = nn.Sequential(
            nn.Conv2d(8, 16, kernel_size=3, stride=1, padding=1),
            nn.GroupNorm(4, 16), # 调整 Group 数量为 4
            nn.LeakyReLU(0.1)
        )
        
        # 3. 深层：最大通道数限制为 32
        self.conv3 = nn.Sequential(
            nn.Conv2d(16, 32, kernel_size=3, stride=1, padding=1),
            nn.GroupNorm(8, 32), # 维持 8 组，每组 4 个通道
            nn.LeakyReLU(0.1),
            nn.Conv2d(32, 32, kernel_size=3, stride=1, padding=1),
            nn.GroupNorm(8, 32)
        )
        
        # 4. 残差匹配：将 16 维特征映射到 32 维
        self.res_shortcut = nn.Conv2d(16, 32, kernel_size=1, stride=1)
        
        self.relu = nn.LeakyReLU(0.1)
        self.flatten = nn.Flatten()
        
        # 自动计算展平后的维度 (在 7x7 视野下，将会是 32 * 7 * 7 = 1568)
        with th.no_grad():
            sample = th.as_tensor(observation_space.sample()[None]).float()
            x = self.conv1(sample)
            x = self.conv2(x)
            x = self.relu(self.conv3(x) + self.res_shortcut(x))
            n_flatten = self.flatten(x).shape[1]

        # 5. 保持 128 维的特征输出拓宽
        self.linear = nn.Sequential(
            nn.Linear(n_flatten, features_dim),
            nn.LeakyReLU(0.1)
        )

    def forward(self, observations: th.Tensor) -> th.Tensor:
        x = self.conv1(observations)
        x = self.conv2(x)
        x = self.relu(self.conv3(x) + self.res_shortcut(x))
        x = self.flatten(x)
        return self.linear(x)