.section .text.start
.globl _start
_start:
  la sp, __stack_top
  call main
  la t0, tohost
  slli a0, a0, 1
  ori a0, a0, 1
  sw a0, 0(t0)
1: j 1b

.section .bss
.align 3
.globl tohost
tohost: .word 0
