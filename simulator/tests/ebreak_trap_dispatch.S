# A minimal RV32 M-mode trap proof for the real cache dispatcher.
.section .text.start
.globl _start
_start:
  la t0, handler
  csrw mtvec, t0
  li a0, 0
  ebreak                  # Must enter handler with mepc pointing here.
  li t1, 1
  bne a0, t1, fail
  li t2, 1
  j done
fail:
  li t2, 3
done:
  la t0, tohost
  sw t2, 0(t0)
1: j 1b

handler:
  csrr t0, mcause
  li t1, 3
  bne t0, t1, fail
  csrr t0, mepc
  addi t0, t0, 4
  csrw mepc, t0
  li a0, 1
  mret
.section .bss
.align 3
.globl tohost
tohost: .word 0
