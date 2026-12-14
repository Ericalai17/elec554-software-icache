OUTPUT_ARCH(riscv)
ENTRY(_start)
SECTIONS {
.app_data_0 0x80000130 : { *(.app_data_0) }
.app_bss_0 0x80000150 (NOLOAD) : { . += 8; }
 tohost = 0x80000150;
 . = 0x81000000;
 .text : { __resident_text_begin = .; *(.text.start) *(.text*) __resident_text_end = .; }
 .rodata : { *(.rodata*) *(.srodata*) }
 .data : { *(.data*) *(.sdata*) }
 .bss (NOLOAD) : { *(.bss*) *(.sbss*) *(COMMON) }
 __resident_end = .;
 ASSERT(. < 0x82000000, "resident manager overlaps cache")
 .cache 0x82000000 (NOLOAD) : { cache_slots = .; . += 256; __cache_end = .; }
 .backing 0x83000000 : { __backing_begin = .; *(.backing) __backing_end = .; }
 /DISCARD/ : { *(.comment) *(.eh_frame*) }
}
