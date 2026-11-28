source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd /root/repos/linux
git describe --contains cfcdef5e3046 | head -1
git show cfcdef5e3046 -- kernel/rcu/tree.c | grep -n "tlimit\|local_clock" | head
git show cfcdef5e3046 --format='%an %cs%n%s' -s
