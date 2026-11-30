# 未提交的大文件清单（2026-11-30）

这些文件都超过 5MB，可以重新生成，所以没有放进 git，只留在本地工作区。提交前的仓库里最大的文件是 7.4MB。下面列出 SHA256，用来核对本地副本。

| 文件 | 字节 | SHA256 | 怎么重新生成 |
|---|---|---|---|
| `recvreq_20261129/out/run1/reqs.json.gz` | 42644712 | `26e952697e4cb1538b8d860549afd85a8b176c11579a5ad7a04ee5c55bd6d630` | WSL `python3 recvreq.py run`（run1～run3 是判据、修订 2、修订 3 各自的结果） |
| `recvreq_20261129/out/run2/reqs.json.gz` | 38446671 | `319999b550999828ad70f5d3ed726fd3d223316dedd13a8c9c8a00a046d001ae` | WSL `python3 recvreq.py run`（run1～run3 是判据、修订 2、修订 3 各自的结果） |
| `recvreq_20261129/out/run3/reqs.json.gz` | 14398091 | `dda875cbb66cc81ec0ddec22f1ab4a5f98d1ab5f67fcfee99b5ebbc9607a3fb2` | WSL `python3 recvreq.py run`（run1～run3 是判据、修订 2、修订 3 各自的结果） |
| `recvreq_20261129/out/reqs.json.gz` | 14395622 | `1ec6554f6178dc76e94d12145772f395abb184b1833f3f8df68d4026b3c50b82` | WSL `python3 recvreq.py run`（run1～run3 是判据、修订 2、修订 3 各自的结果） |
| `recvreq_20261129/out/cross.json` | 6065848 | `80fa20507f9fe5bb8b8575fbca746947ddc4e025595398c81d880cbc354bc775` | WSL `python3 recvreq.py run`（run1～run3 是判据、修订 2、修订 3 各自的结果） |
| `w386am_20261128/out/clusters.json` | 20081982 | `1aae95519071f068f8e923b5b38ab51f412c9994e3c813a61c0bdac9a9543ec2` | WSL `bash run.sh`（w386am，约 75 分钟） |
| `wscan_20261128/out/i386am/clusters.json` | 20081757 | `4b03e5a30a7d4f654b98ed6858b227cf6393a13f4184c99fc54aa80e33031484` | WSL `bash run.sh scan i386am`（wscan） |
| `wfix_20261129/out/i386am/clusters.json` | 20081591 | `622b43d692262db99e16437e9cae30baeeacfbad7e40dfe0dd78778b26e0d9c7` | WSL `bash run.sh scan i386am`（wfix，约 80 分钟） |
