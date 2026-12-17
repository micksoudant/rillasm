// Run outside timed trials. Start from a small process so Python's footprint is excluded.
#define _DEFAULT_SOURCE
#include <stdio.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>
int main(int argc, char **argv) {
    if (argc < 2) return 1;
    pid_t pid = fork();
    if (pid < 0) return 2;
    if (!pid) {
        execvp(argv[1], argv+1);
        _exit(127);
    }
    int status;
    struct rusage usage;
    if (wait4(pid, &status, 0, &usage) != pid || !WIFEXITED(status) || WEXITSTATUS(status)) return 3;
    fprintf(stderr, "%ld\n", usage.ru_maxrss);
    return 0;
}
