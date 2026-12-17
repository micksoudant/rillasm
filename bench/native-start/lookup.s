# Link once with compiler/stream.s. The compiler specializes .rodata for each source.
.intel_syntax noprefix
.section .rodata
.p2align 6
table:
.set i, 0
.rept 256
    .byte i
    .set i, i+1
.endr

.text
.globl rill_main
.type rill_main, @function
rill_main:
    lea r8, [rip + table]
    xor ecx, ecx
.ifdef VBMI
    # Bit 7 selects the table half. VPERMI2B indexes with bits 0..6.
    mov rax, rdx
    and rax, -64
    jz .Ltail
    vmovdqa64 zmm1, [r8]
    vmovdqa64 zmm2, [r8+64]
    vmovdqa64 zmm3, [r8+128]
    vmovdqa64 zmm4, [r8+192]
.p2align 5
.Lvector:
    vmovdqu8 zmm0, [rdi+rcx]
    vpmovb2m k1, zmm0
    vmovdqa64 zmm5, zmm0
    vpermi2b zmm0, zmm1, zmm2
    vpermi2b zmm5, zmm3, zmm4
    vmovdqu8 zmm0{k1}, zmm5
    vmovdqu8 [rsi+rcx], zmm0
    add rcx, 64
    cmp rcx, rax
    jb .Lvector
    vzeroupper
.endif
.Ltail:
    cmp rcx, rdx
    jae .Lreturn
.Lscalar:
    movzx eax, BYTE PTR [rdi+rcx]
    movzx eax, BYTE PTR [r8+rax]
    mov [rsi+rcx], al
    inc rcx
    cmp rcx, rdx
    jb .Lscalar
.Lreturn:
    ret
.size rill_main, .-rill_main
