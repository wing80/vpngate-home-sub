# 日韩家宽出口订阅

VPN Gate 日本 / 韩国志愿者家宽节点，生成 Mihomo / Karing 订阅配置。
每 12 小时自动更新。只含公开节点，不含任何个人凭据。

订阅地址（在 Karing 里添加为配置链接）：

```
https://raw.githubusercontent.com/wing80/vpngate-home-sub/main/home.yaml
```

用法：在客户端里把自己的机场节点设为前置代理（Karing：分流 → 自定义自动选择建分组 → 前置代理选该分组），
再选本订阅的「日本最快」或「韩国最快」。链路为：设备 → 机场前置 → 日韩家宽出口 → 网站。

注意：出口是志愿者家宽，对方能看到访问目标，VPN Gate 官方保留连接日志。
不要在这条线上登重要账号、付款或输入密码。

节点解析思路参考 chuao97/vpngate-home-exit（MIT）。
