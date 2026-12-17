.intel_syntax noprefix
.text
.p2align 5
.globl rill_dot
.type rill_dot, @function
rill_dot:
    xor eax, eax
    vpxor xmm0, xmm0, xmm0
    vpxor xmm1, xmm1, xmm1
    vpxor xmm2, xmm2, xmm2
    vpxor xmm3, xmm3, xmm3
    mov r10, rdx
    and r10, -32
    cmp rax, r10
    jae .L_rill_dot_4_end
.p2align 4
.L_rill_dot_4:
    vmovdqu ymm4, [rdi + rax*4]
    vpmulld ymm4, ymm4, YMMWORD PTR [rsi + rax*4]
    vpaddd ymm0, ymm0, ymm4
    vmovdqu ymm4, [rdi + rax*4 + 32]
    vpmulld ymm4, ymm4, YMMWORD PTR [rsi + rax*4 + 32]
    vpaddd ymm1, ymm1, ymm4
    vmovdqu ymm4, [rdi + rax*4 + 64]
    vpmulld ymm4, ymm4, YMMWORD PTR [rsi + rax*4 + 64]
    vpaddd ymm2, ymm2, ymm4
    vmovdqu ymm4, [rdi + rax*4 + 96]
    vpmulld ymm4, ymm4, YMMWORD PTR [rsi + rax*4 + 96]
    vpaddd ymm3, ymm3, ymm4
    add rax, 32
    cmp rax, r10
    jb .L_rill_dot_4
.L_rill_dot_4_end:
    mov r10, rdx
    and r10, -8
    cmp rax, r10
    jae .L_rill_dot_1_end
.p2align 4
.L_rill_dot_1:
    vmovdqu ymm4, [rdi + rax*4]
    vpmulld ymm4, ymm4, YMMWORD PTR [rsi + rax*4]
    vpaddd ymm0, ymm0, ymm4
    add rax, 8
    cmp rax, r10
    jb .L_rill_dot_1
.L_rill_dot_1_end:
    vpaddd ymm0, ymm0, ymm2
    vpaddd ymm1, ymm1, ymm3
    vpaddd ymm0, ymm0, ymm1
    vextracti128 xmm1, ymm0, 1
    vpaddd xmm0, xmm0, xmm1
    test rdx, 4
    jz .L_rill_dot_small
    vmovdqu xmm4, [rdi + rax*4]
    vpmulld xmm4, xmm4, XMMWORD PTR [rsi + rax*4]
    vpaddd xmm0, xmm0, xmm4
    add rax, 4
.L_rill_dot_small:
    vpsrldq xmm1, xmm0, 8
    vpaddd xmm0, xmm0, xmm1
    vpsrldq xmm1, xmm0, 4
    vpaddd xmm0, xmm0, xmm1
    cmp rax, rdx
    jae .L_rill_dot_done
.L_rill_dot_tail:
    vmovd xmm4, [rdi + rax*4]
    vmovd xmm5, [rsi + rax*4]
    vpmulld xmm4, xmm4, xmm5
    vpaddd xmm0, xmm0, xmm4
    inc rax
    cmp rax, rdx
    jb .L_rill_dot_tail
.L_rill_dot_done:
    vmovd eax, xmm0
    vzeroupper
    ret
.size rill_dot, .-rill_dot
.intel_syntax noprefix
.text
.p2align 5
.globl rill_mix
.type rill_mix, @function
rill_mix:
    vmovd xmm15, ecx
    vpbroadcastd ymm15, xmm15
    xor eax, eax
    mov r10, r8
    and r10, -32
    cmp rax, r10
    jae .L_rill_mix_4_end
.p2align 4
.L_rill_mix_4:
    vmovdqu ymm0, [rsi + rax*4]
    vpmulld ymm0, ymm0, ymm15
    vpaddd ymm0, ymm0, YMMWORD PTR [rdx + rax*4]
    vmovdqu [rdi + rax*4], ymm0
    vmovdqu ymm0, [rsi + rax*4 + 32]
    vpmulld ymm0, ymm0, ymm15
    vpaddd ymm0, ymm0, YMMWORD PTR [rdx + rax*4 + 32]
    vmovdqu [rdi + rax*4 + 32], ymm0
    vmovdqu ymm0, [rsi + rax*4 + 64]
    vpmulld ymm0, ymm0, ymm15
    vpaddd ymm0, ymm0, YMMWORD PTR [rdx + rax*4 + 64]
    vmovdqu [rdi + rax*4 + 64], ymm0
    vmovdqu ymm0, [rsi + rax*4 + 96]
    vpmulld ymm0, ymm0, ymm15
    vpaddd ymm0, ymm0, YMMWORD PTR [rdx + rax*4 + 96]
    vmovdqu [rdi + rax*4 + 96], ymm0
    add rax, 32
    cmp rax, r10
    jb .L_rill_mix_4
.L_rill_mix_4_end:
    mov r10, r8
    and r10, -8
    cmp rax, r10
    jae .L_rill_mix_1_end
.p2align 4
.L_rill_mix_1:
    vmovdqu ymm0, [rsi + rax*4]
    vpmulld ymm0, ymm0, ymm15
    vpaddd ymm0, ymm0, YMMWORD PTR [rdx + rax*4]
    vmovdqu [rdi + rax*4], ymm0
    add rax, 8
    cmp rax, r10
    jb .L_rill_mix_1
.L_rill_mix_1_end:
    test r8, 4
    jz .L_rill_mix_small
    vmovdqu xmm0, [rsi + rax*4]
    vpmulld xmm0, xmm0, xmm15
    vpaddd xmm0, xmm0, XMMWORD PTR [rdx + rax*4]
    vmovdqu [rdi + rax*4], xmm0
    add rax, 4
.L_rill_mix_small:
    cmp rax, r8
    jae .L_rill_mix_done
.L_rill_mix_tail:
    vmovd xmm0, [rsi + rax*4]
    vpmulld xmm0, xmm0, xmm15
    vmovd xmm1, [rdx + rax*4]
    vpaddd xmm0, xmm0, xmm1
    vmovd [rdi + rax*4], xmm0
    inc rax
    cmp rax, r8
    jb .L_rill_mix_tail
.L_rill_mix_done:
    vzeroupper
    ret
.size rill_mix, .-rill_mix
.intel_syntax noprefix
.text
.p2align 5
.globl rill_distance
.type rill_distance, @function
rill_distance:
    xor eax, eax
    vpxor xmm0, xmm0, xmm0
    vpxor xmm1, xmm1, xmm1
    vpxor xmm2, xmm2, xmm2
    vpxor xmm3, xmm3, xmm3
    mov r10, rdx
    and r10, -32
    cmp rax, r10
    jae .L_rill_distance_4_end
.p2align 4
.L_rill_distance_4:
    vmovdqu ymm4, [rdi + rax*4]
    vpsubd ymm4, ymm4, YMMWORD PTR [rsi + rax*4]
    vpmulld ymm4, ymm4, ymm4
    vpaddd ymm0, ymm0, ymm4
    vmovdqu ymm4, [rdi + rax*4 + 32]
    vpsubd ymm4, ymm4, YMMWORD PTR [rsi + rax*4 + 32]
    vpmulld ymm4, ymm4, ymm4
    vpaddd ymm1, ymm1, ymm4
    vmovdqu ymm4, [rdi + rax*4 + 64]
    vpsubd ymm4, ymm4, YMMWORD PTR [rsi + rax*4 + 64]
    vpmulld ymm4, ymm4, ymm4
    vpaddd ymm2, ymm2, ymm4
    vmovdqu ymm4, [rdi + rax*4 + 96]
    vpsubd ymm4, ymm4, YMMWORD PTR [rsi + rax*4 + 96]
    vpmulld ymm4, ymm4, ymm4
    vpaddd ymm3, ymm3, ymm4
    add rax, 32
    cmp rax, r10
    jb .L_rill_distance_4
.L_rill_distance_4_end:
    mov r10, rdx
    and r10, -8
    cmp rax, r10
    jae .L_rill_distance_1_end
.p2align 4
.L_rill_distance_1:
    vmovdqu ymm4, [rdi + rax*4]
    vpsubd ymm4, ymm4, YMMWORD PTR [rsi + rax*4]
    vpmulld ymm4, ymm4, ymm4
    vpaddd ymm0, ymm0, ymm4
    add rax, 8
    cmp rax, r10
    jb .L_rill_distance_1
.L_rill_distance_1_end:
    vpaddd ymm0, ymm0, ymm2
    vpaddd ymm1, ymm1, ymm3
    vpaddd ymm0, ymm0, ymm1
    vextracti128 xmm1, ymm0, 1
    vpaddd xmm0, xmm0, xmm1
    test rdx, 4
    jz .L_rill_distance_small
    vmovdqu xmm4, [rdi + rax*4]
    vpsubd xmm4, xmm4, XMMWORD PTR [rsi + rax*4]
    vpmulld xmm4, xmm4, xmm4
    vpaddd xmm0, xmm0, xmm4
    add rax, 4
.L_rill_distance_small:
    vpsrldq xmm1, xmm0, 8
    vpaddd xmm0, xmm0, xmm1
    vpsrldq xmm1, xmm0, 4
    vpaddd xmm0, xmm0, xmm1
    cmp rax, rdx
    jae .L_rill_distance_done
.L_rill_distance_tail:
    vmovd xmm4, [rdi + rax*4]
    vmovd xmm5, [rsi + rax*4]
    vpsubd xmm4, xmm4, xmm5
    vpmulld xmm4, xmm4, xmm4
    vpaddd xmm0, xmm0, xmm4
    inc rax
    cmp rax, rdx
    jb .L_rill_distance_tail
.L_rill_distance_done:
    vmovd eax, xmm0
    vzeroupper
    ret
.size rill_distance, .-rill_distance
.intel_syntax noprefix
.text
.p2align 5
.globl rill_checksum
.type rill_checksum, @function
rill_checksum:
    mov r11d, 2654435769
    vmovd xmm15, r11d
    vpbroadcastd ymm15, xmm15
    xor eax, eax
    vpxor xmm0, xmm0, xmm0
    vpxor xmm1, xmm1, xmm1
    vpxor xmm2, xmm2, xmm2
    vpxor xmm3, xmm3, xmm3
    mov r10, rsi
    and r10, -32
    cmp rax, r10
    jae .L_rill_checksum_4_end
.p2align 4
.L_rill_checksum_4:
    vmovdqu ymm4, [rdi + rax*4]
    vpxor ymm4, ymm4, ymm15
    vpaddd ymm0, ymm0, ymm4
    vmovdqu ymm4, [rdi + rax*4 + 32]
    vpxor ymm4, ymm4, ymm15
    vpaddd ymm1, ymm1, ymm4
    vmovdqu ymm4, [rdi + rax*4 + 64]
    vpxor ymm4, ymm4, ymm15
    vpaddd ymm2, ymm2, ymm4
    vmovdqu ymm4, [rdi + rax*4 + 96]
    vpxor ymm4, ymm4, ymm15
    vpaddd ymm3, ymm3, ymm4
    add rax, 32
    cmp rax, r10
    jb .L_rill_checksum_4
.L_rill_checksum_4_end:
    mov r10, rsi
    and r10, -8
    cmp rax, r10
    jae .L_rill_checksum_1_end
.p2align 4
.L_rill_checksum_1:
    vmovdqu ymm4, [rdi + rax*4]
    vpxor ymm4, ymm4, ymm15
    vpaddd ymm0, ymm0, ymm4
    add rax, 8
    cmp rax, r10
    jb .L_rill_checksum_1
.L_rill_checksum_1_end:
    vpaddd ymm0, ymm0, ymm2
    vpaddd ymm1, ymm1, ymm3
    vpaddd ymm0, ymm0, ymm1
    vextracti128 xmm1, ymm0, 1
    vpaddd xmm0, xmm0, xmm1
    test rsi, 4
    jz .L_rill_checksum_small
    vmovdqu xmm4, [rdi + rax*4]
    vpxor xmm4, xmm4, xmm15
    vpaddd xmm0, xmm0, xmm4
    add rax, 4
.L_rill_checksum_small:
    vpsrldq xmm1, xmm0, 8
    vpaddd xmm0, xmm0, xmm1
    vpsrldq xmm1, xmm0, 4
    vpaddd xmm0, xmm0, xmm1
    cmp rax, rsi
    jae .L_rill_checksum_done
.L_rill_checksum_tail:
    vmovd xmm4, [rdi + rax*4]
    vpxor xmm4, xmm4, xmm15
    vpaddd xmm0, xmm0, xmm4
    inc rax
    cmp rax, rsi
    jb .L_rill_checksum_tail
.L_rill_checksum_done:
    vmovd eax, xmm0
    imul eax, eax, 16777619
    vzeroupper
    ret
.size rill_checksum, .-rill_checksum
.section .note.GNU-stack,"",@progbits
