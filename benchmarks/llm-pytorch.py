# Same tiny transformer in Python+PyTorch style (counted, NOT run:
# torch is not installed on this machine). D=32, T=24, 2 layers, H=2.
import torch, torch.nn as nn, torch.nn.functional as F

vocab = "abcdefghijklmnopqrstuvwxyz ."
text = ("vihan cargox banata hai. cargox tez hai. cargox asaan hai. "
        "vihan game banata hai. game mazedaar hai. cargox me website "
        "banti hai. website sundar hai. vihan llm banata hai. llm "
        "seekhta hai. data se llm seekhta hai. cargox tez hai aur "
        "asaan hai. vihan khush hai. ") * 4
V, D, T, H = len(vocab), 32, 24, 2
ids = torch.tensor([vocab.index(c) for c in text])

class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.qkv = nn.Linear(D, 3 * D, bias=False)
        self.proj = nn.Linear(D, D, bias=False)
        self.mlp = nn.Sequential(nn.Linear(D, 64), nn.ReLU(),
                                 nn.Linear(64, D))
    def forward(self, x):
        B, S, _ = x.shape
        q, k, v = self.qkv(x).chunk(3, dim=-1)
        q = q.view(B, S, H, D // H).transpose(1, 2)
        k = k.view(B, S, H, D // H).transpose(1, 2)
        v = v.view(B, S, H, D // H).transpose(1, 2)
        att = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        x = x + self.proj(att.transpose(1, 2).reshape(B, S, D))
        return x + self.mlp(x)

class TinyLLM(nn.Module):
    def __init__(self):
        super().__init__()
        self.emb = nn.Embedding(V, D)
        self.pos = nn.Embedding(T, D)
        self.blocks = nn.Sequential(Block(), Block())
        self.head = nn.Linear(D, V)
    def forward(self, idx):
        x = self.emb(idx) + self.pos(torch.arange(idx.shape[1]))
        return self.head(self.blocks(x))

model = TinyLLM()
print("params", sum(p.numel() for p in model.parameters()))
opt = torch.optim.Adam(model.parameters(), lr=0.008)
for step in range(1, 301):
    starts = torch.randint(len(ids) - T - 1, (8,))
    xb = torch.stack([ids[s:s + T] for s in starts])
    yb = torch.stack([ids[s + 1:s + T + 1] for s in starts])
    loss = F.cross_entropy(model(xb).view(-1, V), yb.view(-1))
    opt.zero_grad(); loss.backward(); opt.step()
    if step == 1 or step % 50 == 0:
        print("step", step, "loss", loss.item())
ctx = [vocab.index(c) for c in "vihan "]
for _ in range(90):
    idx = torch.tensor([ctx[-T:]])
    nxt = model(idx)[0, -1].argmax().item()
    ctx.append(nxt)
print("".join(vocab[i] for i in ctx))
