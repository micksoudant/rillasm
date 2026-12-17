# Standalone Linux x86-64 byte-map driver. No libc or dynamic loader required.
.intel_syntax noprefix
.bss
.p2align 6
.Linput:  .skip 65536
.Loutput: .skip 65536
.text
.globl _start
.type _start, @function
_start:
    xor ebp, ebp
    and rsp, -16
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
    jz .Ldone
    mov r12, rax
    lea rdi, [rip + .Linput]
    lea r13, [rip + .Loutput]
    mov rsi, r13
    mov rdx, r12
    call rill_main
.Lwrite:
    mov eax, 1
    mov edi, 1
    mov rsi, r13
    mov rdx, r12
    syscall
    cmp rax, -4
    je .Lwrite
    test rax, rax
    jle .Lerror
    add r13, rax
    sub r12, rax
    jne .Lwrite
    jmp .Lread
.Lerror:
    mov edi, 1
    jmp .Lexit
.Ldone:
    xor edi, edi
.Lexit:
    mov eax, 60
    syscall
.size _start, .-_start
.section .note.GNU-stack,"",@progbits
