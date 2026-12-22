import os
import matplotlib.pyplot as plt
from stable_baselines3.common.callbacks import BaseCallback

class LossPlotCallback(BaseCallback):
    """在训练过程中收集 Loss 数据，并在训练结束时自动绘制并保存 Loss 曲线图"""
    def __init__(self, save_path="figures/loss_curve.png", verbose=0):
        super().__init__(verbose)
        self.save_path = save_path
        self.timesteps = []
        self.losses = []
        self.policy_losses = []
        self.value_losses = []

    def _on_step(self) -> bool:
        return True

    def _record_metrics(self):
        logs = self.logger.name_to_value
        if "train/loss" in logs:
            # 避免重复记录同一批次的数据
            if not self.timesteps or self.num_timesteps != self.timesteps[-1]:
                self.timesteps.append(self.num_timesteps)
                self.losses.append(logs.get("train/loss", 0))
                self.policy_losses.append(logs.get("train/policy_gradient_loss", 0))
                self.value_losses.append(logs.get("train/value_loss", 0))

    def _on_rollout_start(self) -> None:
        self._record_metrics()

    def _on_training_end(self) -> None:
        self._record_metrics()
        self.plot_and_save()

    def plot_and_save(self):
        if not self.timesteps:
            print("未提取到 Loss 数据。")
            return

        # 确保输出目录存在
        os.makedirs(os.path.dirname(self.save_path), exist_ok=True)
        
        plt.figure(figsize=(10, 6))
        plt.plot(self.timesteps, self.losses, label="Total Loss", color="crimson", linewidth=1.5)
        plt.plot(self.timesteps, self.policy_losses, label="Policy Loss", color="royalblue", linestyle="--")
        plt.plot(self.timesteps, self.value_losses, label="Value Loss", color="forestgreen", linestyle=":")
        
        plt.xlabel("Timesteps")
        plt.ylabel("Loss Value")
        plt.title("PPO Training Loss Curves")
        plt.legend()
        plt.grid(True, linestyle="--", alpha=0.6)
        plt.tight_layout()
        plt.savefig(self.save_path, dpi=300)
        plt.close()
        print(f"\n[成功] Loss 曲线图已保存至: {self.save_path}")