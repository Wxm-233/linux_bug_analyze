source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd /root/repos/linux
echo "== HEAD / known revs"; git log -1 --format='%h %cs %s' df2908090cda; git log -1 --format='%h %cs %s' 65e4fd942f72 2>/dev/null
echo "== lines at df"; git show df2908090cda:kernel/rcu/tree.c | grep -n "tlimit" 
echo "== lines at 65e4fd942f72"; git show 65e4fd942f72:kernel/rcu/tree.c 2>/dev/null | grep -n "tlimit"
echo "== commits touching 'long tlimit' / 'tlimit ='"; git log --format='%h %cs %an | %s' -S'long tlimit' -- kernel/rcu/tree.c | cat
git log --format='%h %cs %an | %s' -G'tlimit' -- kernel/rcu/tree.c | head -12 | cat
echo "== describe"; for c in $(git log --format=%h -S'long tlimit' -- kernel/rcu/tree.c); do git describe --contains $c 2>/dev/null | head -1; git show $c --stat --format='%H%n%s%n%b' | head -40; done
