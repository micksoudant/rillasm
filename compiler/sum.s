# Linux x86-64. Sum independent blocks modulo 2^64, print once on EOF.
.intel_syntax noprefix
.bss
.p2align 6
.Linput: .skip 65536
.text
.globl _start
.type _start, @function
_start:
    and rsp, -16
    xor r12d, r12d
.Lread:
    xor eax, eax
    xor edi, edi
    lea rsi, [rip + .Linput]
    mov edx, 65536
    syscall
    cmp rax, -4
    je .Lread
    test rax, rax
    js .Lerror
    jz .Lformat
    lea rdi, [rip + .Linput]
    mov rsi, rax
    call rill_main
    add r12, rax
    jmp .Lread
.Lformat:
    # Reuse the read buffer. Write the digits backwards, including one for zero.
    lea rsi, [rip + .Linput + 20]
    mov byte ptr [rsi], 10
    mov rax, r12
    mov ecx, 10
.Ldigit:
    xor edx, edx
    div rcx
    add dl, 48
    dec rsi
    mov [rsi], dl
    test rax, rax
    jnz .Ldigit
    lea rdx, [rip + .Linput + 21]
    sub rdx, rsi
.Lwrite:
    mov eax, 1
    mov edi, 1
    syscall
    cmp rax, -4
    je .Lwrite
    test rax, rax
    jle .Lerror
    add rsi, rax
    sub rdx, rax
    jne .Lwrite
    xor edi, edi
    jmp .Lexit
.Lerror:
    mov edi, 1
.Lexit:
    mov eax, 60
    syscall
.size _start, .-_start
.section .note.GNU-stack,"",@progbits
