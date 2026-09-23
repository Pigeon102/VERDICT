import torch
from rfdetr import RFDETRMedium

torch.cuda.reset_peak_memory_stats()

m = RFDETRMedium(trust_checkpoint=True)
net = m.model.model.to("cuda")
net.train()
res = m.model.resolution

x = torch.randn(16, 3, res, res, device="cuda")
opt = torch.optim.AdamW(net.parameters(), lr=1e-4)
for _ in range(3):
    opt.zero_grad()
    out = net(x)
    loss = sum(v.float().sum() for v in out.values() if torch.is_tensor(v))
    loss.backward()
    opt.step()

peak_gb = torch.cuda.max_memory_allocated() / (1024 ** 3)
print(f"RF-DETR-M peak VRAM at batch_size=16, res={res}: {peak_gb:.2f} GB")
