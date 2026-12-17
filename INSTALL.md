# RillASM installation

Created by [Mick Soudant](https://github.com/micksoudant). Get the standalone tar and SHA256SUMS from the [official releases](https://github.com/micksoudant/rillasm/releases). The GitHub-generated source archives contain the development checkout.

RillASM is distributed under the [Apache License 2.0](LICENSE). Preserve applicable [notices](NOTICE) when redistributing it. The standalone skill includes its own copies. See [contributors and runtime code](CONTRIBUTING.md) for distribution guidance.

Check the archive SHA-256 against the digest from the verified release revision. A checksum stored beside a file can detect accidental changes but cannot authenticate its origin. Extract into a fresh directory as a regular user. Keep the launcher and its skills directory together. The release manifest identifies the exact version, Git commit and file digests.

## Requirements

Use Linux with a POSIX shell, Python 3.10 or later, GCC with C11 and libc development files, GNU binutils and coreutils. The graphical demo also requires SDL3 development libraries. Linux x86-64 is the tested compiler host. Linux AArch64 programs have been executed with QEMU. See the [platform matrix](docs/PLATFORMS.md) for cross tools and limitations. Use trusted code, compilers and private cache directories. The toolchain does not sandbox programs.

## Start

From the extracted directory, add it to PATH for the current shell or link its rill file into a directory already on PATH. The following commands need no repository or network access.

```sh
export PATH="$PWD:$PATH"
rill --version
rill symbols examples/projects/rollup --name add
rill test examples/projects/rollup --json
printf 'a\nb\n' | rill run examples/lines.rill
```

Expect a declaration for lines.add, three passing tests and the number 2. Use a separate working directory for new projects and build outputs. For a skill-based agent supply the complete skills/rillasm directory and start with [SKILL.md](skills/rillasm/SKILL.md). Its Python entry point runs independently of the launcher.

## Short agent sessions

Use `rill ref start` to read the optional [short profile](skills/rillasm/SHORT.md). To install this profile for an agent, copy the complete skill to a new trusted directory named rillasm and replace SKILL.md there with SHORT.md. Keep the extracted distribution unchanged. Run `rill ref` to discover focused lookup and `rill ref speed` before tuning. Use `rill compact FILE -q` for a checked, tighter source view.

For repeated builds, optionally make a private working copy of the launcher and skills. From that separate copy run `python3 -E -S -m compileall --invalidation-mode checked-hash -q skills/rillasm/scripts` once. The launcher can read the validated Python bytecode without writing new caches. Use only a directory and generated files you trust. This optimization affects compiler startup. It does not cache generated assembly. Keep these extra files outside the verified distribution.

## Verify the package

On Linux x86-64 add file, grep, Netpbm, libjpeg-turbo and LZ4 command-line tools. Run the following in a fresh extraction. The check verifies exact membership and hashes before and after the tests. It uses a temporary project and executes native code. Extra files such as compiler outputs cause the membership check to fail.

```sh
python3 -E -S -B tools/install_check.py x86-64 portable
```

With the documented cross tools add aarch64 and macos-arm64 as further arguments. The last route only links. Inspect the JSON for project repair, cache status, C caller checks and executed fixtures. A GCC driver that cannot be fingerprinted reports cache bypass.

## Reference

- [RillASM 1.1 release notes](RELEASE.md)
- [Release policy and migration](docs/COMPATIBILITY.md)
- [Command line and schemas](docs/schema/1/README.md)
- [Source contract and project manifests](skills/rillasm/references/contract.md)
- [Application library](skills/rillasm/references/apps.md)
- [Kernel grammar and C ABI](skills/rillasm/references/language.md)
