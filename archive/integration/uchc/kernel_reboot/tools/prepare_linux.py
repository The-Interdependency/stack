"""Insert the fixed-size native link location into the Linux real-time wakeup path."""
from pathlib import Path
import sys
tree=Path(sys.argv[1])
p=tree/'kernel/sched/rt.c'
s=p.read_text()
anchor='static void __enqueue_rt_entity('
original='''if (flags & ENQUEUE_HEAD)
			list_add(&rt_se->run_list, queue);'''
hook='''if ((flags & ENQUEUE_WAKEUP) && !(flags & ENQUEUE_HEAD))
			uchc_enqueue_wake(queue, &rt_se->run_list);
		else if (flags & ENQUEUE_HEAD)
			list_add(&rt_se->run_list, queue);'''
if 'uchc_enqueue_wake' in s: sys.exit('Linux tree already prepared')
if s.count(anchor) != 1 or s.count(original) != 1:
    sys.exit('Linux scheduler source differs at the hook')
declaration=r'''/* Native leaf assembled from a UCHC operation record before boot.
 * The caller holds the runqueue lock. Explicit head insertions retain Linux semantics. */
static_assert(sizeof(void *) == 8 && offsetof(struct list_head, next) == 0 &&
              offsetof(struct list_head, prev) == 8);
extern void uchc_enqueue_wake(struct list_head *head, struct list_head *node);
asm(".pushsection .text,\"ax\"\n"
    ".balign 16\n.globl uchc_enqueue_wake\n"
    ".type uchc_enqueue_wake,%function\n"
    "uchc_enqueue_wake:\n.fill 128,1,0xcc\n"
    ".size uchc_enqueue_wake,.-uchc_enqueue_wake\n.popsection\n");

static int __init uchc_report_policy(void)
{
        pr_notice("UCHC active scheduler text %32phN\n", (const void *)uchc_enqueue_wake);
        return 0;
}
late_initcall(uchc_report_policy);

'''
p.write_text(s.replace(anchor,declaration+anchor).replace(original,hook))
