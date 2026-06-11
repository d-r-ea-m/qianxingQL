from __future__ import annotations

import argparse
from pathlib import Path

from demo_dataset import load_transitions


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="使用专家演示数据做行为克隆预训练。")
    parser.add_argument("--dataset", required=True, help="演示数据 npz 文件路径")
    parser.add_argument("--output", required=True, help="行为克隆模型输出路径")
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--batch-size", type=int, default=256)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--hidden-dim", type=int, default=256)
    parser.add_argument("--output-format", choices=["bc", "sac_actor"], default="bc")
    return parser.parse_args()


def main() -> None:
    try:
        import torch
        from torch import nn
        from torch.utils.data import DataLoader, TensorDataset
    except ImportError as exc:
        raise RuntimeError("运行行为克隆预训练需要安装 PyTorch。") from exc

    args = parse_args()
    transitions = load_transitions(args.dataset)
    obs = transitions["obs"].astype("float32")
    actions = transitions["action"].astype("float32")

    dataset = TensorDataset(torch.from_numpy(obs), torch.from_numpy(actions))
    loader = DataLoader(dataset, batch_size=args.batch_size, shuffle=True, drop_last=False)

    model = nn.Sequential(
        nn.Linear(obs.shape[1], args.hidden_dim),
        nn.ReLU(),
        nn.Linear(args.hidden_dim, args.hidden_dim),
        nn.ReLU(),
        nn.Linear(args.hidden_dim, actions.shape[1]),
        nn.Tanh(),
    )
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)
    criterion = nn.MSELoss()

    model.train()
    for epoch in range(args.epochs):
        epoch_loss = 0.0
        for batch_obs, batch_action in loader:
            pred_action = model(batch_obs)
            loss = criterion(pred_action, batch_action)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            epoch_loss += float(loss.item()) * len(batch_obs)
        epoch_loss /= max(len(dataset), 1)
        print(f"[BC] epoch={epoch + 1:03d} loss={epoch_loss:.6f}")

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    checkpoint = {
        "policy_state_dict": model.state_dict(),
        "obs_dim": obs.shape[1],
        "action_dim": actions.shape[1],
        "hidden_dim": args.hidden_dim,
        "format": args.output_format,
    }
    if args.output_format == "sac_actor":
        checkpoint["latent_pi_state_dict"] = {
            "0.weight": model[0].weight.detach().cpu(),
            "0.bias": model[0].bias.detach().cpu(),
            "2.weight": model[2].weight.detach().cpu(),
            "2.bias": model[2].bias.detach().cpu(),
        }
        checkpoint["mu_state_dict"] = {
            "weight": model[4].weight.detach().cpu(),
            "bias": model[4].bias.detach().cpu(),
        }
    torch.save(checkpoint, output)
    print(f"saved behavior cloning checkpoint to {output}")


if __name__ == "__main__":
    main()
