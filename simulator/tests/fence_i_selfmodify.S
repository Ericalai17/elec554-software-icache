# RV32IM/Zifencei test: execute a decoded instruction, overwrite it, fence.i,
# re-execute that same SRAM address, and report the new result via tohost.
.section .text.start
.globl _start
_start:
  jal ra, target
  la t0, target
  li t1, 0x00100513       # addi a0,zero,1
  sw t1, 0(t0)
  fence.i
  jal ra, target
  li t2, 1
  bne a0, t2, fail
  li t3, 1
  j done
fail:
  li t3, 3
 done:
  la t0, tohost
  sw t3, 0(t0)
1: j 1b

target:
  addi a0, zero, 0
  ret
.section .bss
.align 3
.globl tohost
tohost: .word 0
