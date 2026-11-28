savedcmd_edimax_h2c.o := gcc -Wp,-MMD,./.edimax_h2c.o.d -nostdinc -I/root/edimax-native-build/linux/arch/x86/include -I/root/edimax-native-build/linux/arch/x86/include/generated -I/root/edimax-native-build/linux/include -I/root/edimax-native-build/linux/include -I/root/edimax-native-build/linux/arch/x86/include/uapi -I/root/edimax-native-build/linux/arch/x86/include/generated/uapi -I/root/edimax-native-build/linux/include/uapi -I/root/edimax-native-build/linux/include/generated/uapi -include /root/edimax-native-build/linux/include/linux/compiler-version.h -include /root/edimax-native-build/linux/include/linux/kconfig.h -include /root/edimax-native-build/linux/include/linux/compiler_types.h -D__KERNEL__ -std=gnu11 -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -mno-sse -mno-mmx -mno-sse2 -mno-3dnow -mno-avx -mno-sse4a -fcf-protection=branch -fno-jump-tables -m64 -falign-jumps=1 -falign-loops=1 -mno-80387 -mno-fp-ret-in-387 -mpreferred-stack-boundary=3 -mskip-rax-setup -march=x86-64 -mtune=generic -mno-red-zone -mcmodel=kernel -mstack-protector-guard-reg=gs -mstack-protector-guard-symbol=__ref_stack_chk_guard -Wno-sign-compare -fno-asynchronous-unwind-tables -mindirect-branch=thunk-extern -mindirect-branch-register -mindirect-branch-cs-prefix -mfunction-return=thunk-extern -fno-jump-tables -fpatchable-function-entry=16,16 -fno-delete-null-pointer-checks -O2 -fno-allow-store-data-races -fstack-protector-strong -fno-omit-frame-pointer -fno-optimize-sibling-calls -fzero-init-padding-bits=all -fno-stack-clash-protection -pg -mrecord-mcount -mfentry -DCC_USING_FENTRY -fmin-function-alignment=16 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fconserve-stack -fno-builtin-wcslen -Wall -Wextra -Wundef -Werror=implicit-function-declaration -Werror=implicit-int -Werror=return-type -Werror=strict-prototypes -Wno-format-security -Wno-trigraphs -Wno-frame-address -Wno-address-of-packed-member -Wmissing-declarations -Wmissing-prototypes -Wframe-larger-than=2048 -Wno-main -Wno-dangling-pointer -Wvla-larger-than=1 -Wno-pointer-sign -Wcast-function-type -Wno-unterminated-string-initialization -Wno-array-bounds -Wno-stringop-overflow -Wno-alloc-size-larger-than -Wimplicit-fallthrough=5 -Werror=date-time -Werror=incompatible-pointer-types -Werror=designated-init -Wenum-conversion -Wunused -Wno-unused-but-set-variable -Wno-unused-const-variable -Wno-packed-not-aligned -Wno-format-overflow -Wno-format-truncation -Wno-stringop-truncation -Wno-override-init -Wno-missing-field-initializers -Wno-type-limits -Wno-shift-negative-value -Wno-maybe-uninitialized -Wno-sign-compare -Wno-unused-parameter -g -DGCC_PLUGINS  -DMODULE  -DKBUILD_BASENAME='"edimax_h2c"' -DKBUILD_MODNAME='"edimax_h2c"' -D__KBUILD_MODNAME=kmod_edimax_h2c -c -o edimax_h2c.o edimax_h2c.c   ; /root/edimax-native-build/linux/tools/objtool/objtool --hacks=jump_label --hacks=noinstr --hacks=skylake --ibt --retpoline --rethunk --stackval --static-call --uaccess --prefix=16  --link  --module edimax_h2c.o

source_edimax_h2c.o := edimax_h2c.c

deps_edimax_h2c.o := \
  /root/edimax-native-build/linux/include/linux/compiler-version.h \
    $(wildcard include/config/CC_VERSION_TEXT) \
  /root/edimax-native-build/linux/include/generated/gcc-plugins.h \
  /root/edimax-native-build/linux/include/linux/kconfig.h \
    $(wildcard include/config/CPU_BIG_ENDIAN) \
    $(wildcard include/config/BOOGER) \
    $(wildcard include/config/FOO) \
  /root/edimax-native-build/linux/include/linux/compiler_types.h \
    $(wildcard include/config/DEBUG_INFO_BTF) \
    $(wildcard include/config/PAHOLE_HAS_BTF_TAG) \
    $(wildcard include/config/FUNCTION_ALIGNMENT) \
    $(wildcard include/config/CC_HAS_SANE_FUNCTION_ALIGNMENT) \
    $(wildcard include/config/X86_64) \
    $(wildcard include/config/ARM64) \
    $(wildcard include/config/LD_DEAD_CODE_DATA_ELIMINATION) \
    $(wildcard include/config/LTO_CLANG) \
    $(wildcard include/config/HAVE_ARCH_COMPILER_H) \
    $(wildcard include/config/KCSAN) \
    $(wildcard include/config/CC_HAS_ASSUME) \
    $(wildcard include/config/CC_HAS_COUNTED_BY) \
    $(wildcard include/config/CC_HAS_MULTIDIMENSIONAL_NONSTRING) \
    $(wildcard include/config/UBSAN_INTEGER_WRAP) \
    $(wildcard include/config/CFI) \
    $(wildcard include/config/ARCH_USES_CFI_GENERIC_LLVM_PASS) \
    $(wildcard include/config/CC_HAS_ASM_INLINE) \
  /root/edimax-native-build/linux/include/linux/compiler-context-analysis.h \
  /root/edimax-native-build/linux/include/linux/compiler_attributes.h \
  /root/edimax-native-build/linux/include/linux/compiler-gcc.h \
    $(wildcard include/config/ARCH_USE_BUILTIN_BSWAP) \
    $(wildcard include/config/SHADOW_CALL_STACK) \
    $(wildcard include/config/KCOV) \
    $(wildcard include/config/CC_HAS_TYPEOF_UNQUAL) \
  /root/edimax-native-build/linux/include/linux/module.h \
    $(wildcard include/config/MODULES) \
    $(wildcard include/config/SYSFS) \
    $(wildcard include/config/MODULES_TREE_LOOKUP) \
    $(wildcard include/config/LIVEPATCH) \
    $(wildcard include/config/STACKTRACE_BUILD_ID) \
    $(wildcard include/config/ARCH_USES_CFI_TRAPS) \
    $(wildcard include/config/MODULE_SIG) \
    $(wildcard include/config/GENERIC_BUG) \
    $(wildcard include/config/KALLSYMS) \
    $(wildcard include/config/SMP) \
    $(wildcard include/config/TRACEPOINTS) \
    $(wildcard include/config/TREE_SRCU) \
    $(wildcard include/config/BPF_EVENTS) \
    $(wildcard include/config/DEBUG_INFO_BTF_MODULES) \
    $(wildcard include/config/JUMP_LABEL) \
    $(wildcard include/config/TRACING) \
    $(wildcard include/config/EVENT_TRACING) \
    $(wildcard include/config/DYNAMIC_FTRACE) \
    $(wildcard include/config/KPROBES) \
    $(wildcard include/config/HAVE_STATIC_CALL_INLINE) \
    $(wildcard include/config/KUNIT) \
    $(wildcard include/config/PRINTK_INDEX) \
    $(wildcard include/config/MODULE_UNLOAD) \
    $(wildcard include/config/CONSTRUCTORS) \
    $(wildcard include/config/FUNCTION_ERROR_INJECTION) \
    $(wildcard include/config/DYNAMIC_DEBUG_CORE) \
    $(wildcard include/config/MITIGATION_RETPOLINE) \
  /root/edimax-native-build/linux/include/linux/list.h \
    $(wildcard include/config/LIST_HARDENED) \
    $(wildcard include/config/DEBUG_LIST) \
  /root/edimax-native-build/linux/include/linux/container_of.h \
  /root/edimax-native-build/linux/include/linux/build_bug.h \
  /root/edimax-native-build/linux/include/linux/compiler.h \
    $(wildcard include/config/TRACE_BRANCH_PROFILING) \
    $(wildcard include/config/PROFILE_ALL_BRANCHES) \
    $(wildcard include/config/OBJTOOL) \
    $(wildcard include/config/64BIT) \
  /root/edimax-native-build/linux/arch/x86/include/generated/asm/rwonce.h \
  /root/edimax-native-build/linux/include/asm-generic/rwonce.h \
  /root/edimax-native-build/linux/include/linux/kasan-checks.h \
    $(wildcard include/config/KASAN_GENERIC) \
    $(wildcard include/config/KASAN_SW_TAGS) \
  /root/edimax-native-build/linux/include/linux/types.h \
    $(wildcard include/config/HAVE_UID16) \
    $(wildcard include/config/UID16) \
    $(wildcard include/config/ARCH_DMA_ADDR_T_64BIT) \
    $(wildcard include/config/PHYS_ADDR_T_64BIT) \
    $(wildcard include/config/ARCH_32BIT_USTAT_F_TINODE) \
  /root/edimax-native-build/linux/include/uapi/linux/types.h \
  /root/edimax-native-build/linux/arch/x86/include/generated/uapi/asm/types.h \
  /root/edimax-native-build/linux/include/uapi/asm-generic/types.h \
  /root/edimax-native-build/linux/include/asm-generic/int-ll64.h \
  /root/edimax-native-build/linux/include/uapi/asm-generic/int-ll64.h \
  /root/edimax-native-build/linux/arch/x86/include/uapi/asm/bitsperlong.h \
  /root/edimax-native-build/linux/include/asm-generic/bitsperlong.h \
  /root/edimax-native-build/linux/include/uapi/asm-generic/bitsperlong.h \
  /root/edimax-native-build/linux/include/uapi/linux/posix_types.h \
  /root/edimax-native-build/linux/include/linux/stddef.h \
  /root/edimax-native-build/linux/include/uapi/linux/stddef.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/posix_types.h \
    $(wildcard include/config/X86_32) \
  /root/edimax-native-build/linux/arch/x86/include/uapi/asm/posix_types_64.h \
  /root/edimax-native-build/linux/include/uapi/asm-generic/posix_types.h \
  /root/edimax-native-build/linux/include/linux/kcsan-checks.h \
    $(wildcard include/config/KCSAN_WEAK_MEMORY) \
    $(wildcard include/config/KCSAN_IGNORE_ATOMICS) \
  /root/edimax-native-build/linux/include/linux/poison.h \
    $(wildcard include/config/ILLEGAL_POINTER_VALUE) \
  /root/edimax-native-build/linux/include/linux/const.h \
  /root/edimax-native-build/linux/include/vdso/const.h \
  /root/edimax-native-build/linux/include/uapi/linux/const.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/barrier.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/alternative.h \
    $(wildcard include/config/CALL_THUNKS) \
    $(wildcard include/config/MITIGATION_ITS) \
    $(wildcard include/config/MITIGATION_RETHUNK) \
  /root/edimax-native-build/linux/include/linux/stringify.h \
  /root/edimax-native-build/linux/include/linux/objtool.h \
    $(wildcard include/config/FRAME_POINTER) \
    $(wildcard include/config/NOINSTR_VALIDATION) \
    $(wildcard include/config/MITIGATION_UNRET_ENTRY) \
    $(wildcard include/config/MITIGATION_SRSO) \
  /root/edimax-native-build/linux/include/linux/objtool_types.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/asm.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/extable_fixup_types.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/bug.h \
    $(wildcard include/config/DEBUG_BUGVERBOSE) \
  /root/edimax-native-build/linux/include/linux/instrumentation.h \
  /root/edimax-native-build/linux/include/asm-generic/bug.h \
    $(wildcard include/config/BUG) \
    $(wildcard include/config/GENERIC_BUG_RELATIVE_POINTERS) \
  /root/edimax-native-build/linux/include/linux/once_lite.h \
  /root/edimax-native-build/linux/include/linux/panic.h \
    $(wildcard include/config/PANIC_TIMEOUT) \
  /root/edimax-native-build/linux/include/linux/stdarg.h \
  /root/edimax-native-build/linux/include/linux/printk.h \
    $(wildcard include/config/MESSAGE_LOGLEVEL_DEFAULT) \
    $(wildcard include/config/CONSOLE_LOGLEVEL_DEFAULT) \
    $(wildcard include/config/CONSOLE_LOGLEVEL_QUIET) \
    $(wildcard include/config/EARLY_PRINTK) \
    $(wildcard include/config/PRINTK) \
    $(wildcard include/config/DYNAMIC_DEBUG) \
  /root/edimax-native-build/linux/include/linux/init.h \
    $(wildcard include/config/MEMORY_HOTPLUG) \
    $(wildcard include/config/HAVE_ARCH_PREL32_RELOCATIONS) \
  /root/edimax-native-build/linux/include/linux/kern_levels.h \
  /root/edimax-native-build/linux/include/linux/linkage.h \
    $(wildcard include/config/ARCH_USE_SYM_ANNOTATIONS) \
  /root/edimax-native-build/linux/include/linux/export.h \
    $(wildcard include/config/MODVERSIONS) \
    $(wildcard include/config/GENDWARFKSYMS) \
  /root/edimax-native-build/linux/arch/x86/include/asm/linkage.h \
    $(wildcard include/config/CALL_PADDING) \
    $(wildcard include/config/MITIGATION_SLS) \
    $(wildcard include/config/FUNCTION_PADDING_BYTES) \
    $(wildcard include/config/UML) \
  /root/edimax-native-build/linux/arch/x86/include/asm/ibt.h \
    $(wildcard include/config/X86_KERNEL_IBT) \
  /root/edimax-native-build/linux/include/linux/ratelimit_types.h \
  /root/edimax-native-build/linux/include/linux/bits.h \
  /root/edimax-native-build/linux/include/vdso/bits.h \
  /root/edimax-native-build/linux/include/uapi/linux/bits.h \
  /root/edimax-native-build/linux/include/linux/overflow.h \
  /root/edimax-native-build/linux/include/linux/limits.h \
  /root/edimax-native-build/linux/include/uapi/linux/limits.h \
  /root/edimax-native-build/linux/include/vdso/limits.h \
  /root/edimax-native-build/linux/include/uapi/linux/param.h \
  /root/edimax-native-build/linux/arch/x86/include/generated/uapi/asm/param.h \
  /root/edimax-native-build/linux/include/asm-generic/param.h \
    $(wildcard include/config/HZ) \
  /root/edimax-native-build/linux/include/uapi/asm-generic/param.h \
  /root/edimax-native-build/linux/include/linux/spinlock_types_raw.h \
    $(wildcard include/config/DEBUG_SPINLOCK) \
    $(wildcard include/config/DEBUG_LOCK_ALLOC) \
  /root/edimax-native-build/linux/arch/x86/include/asm/spinlock_types.h \
  /root/edimax-native-build/linux/include/asm-generic/qspinlock_types.h \
    $(wildcard include/config/NR_CPUS) \
  /root/edimax-native-build/linux/include/asm-generic/qrwlock_types.h \
  /root/edimax-native-build/linux/arch/x86/include/uapi/asm/byteorder.h \
  /root/edimax-native-build/linux/include/linux/byteorder/little_endian.h \
  /root/edimax-native-build/linux/include/uapi/linux/byteorder/little_endian.h \
  /root/edimax-native-build/linux/include/linux/swab.h \
  /root/edimax-native-build/linux/include/uapi/linux/swab.h \
  /root/edimax-native-build/linux/arch/x86/include/uapi/asm/swab.h \
  /root/edimax-native-build/linux/include/linux/byteorder/generic.h \
  /root/edimax-native-build/linux/include/linux/lockdep_types.h \
    $(wildcard include/config/PROVE_RAW_LOCK_NESTING) \
    $(wildcard include/config/LOCKDEP) \
    $(wildcard include/config/LOCK_STAT) \
  /root/edimax-native-build/linux/include/linux/dynamic_debug.h \
  /root/edimax-native-build/linux/include/linux/jump_label.h \
    $(wildcard include/config/HAVE_ARCH_JUMP_LABEL_RELATIVE) \
  /root/edimax-native-build/linux/include/linux/cleanup.h \
  /root/edimax-native-build/linux/include/linux/err.h \
  /root/edimax-native-build/linux/arch/x86/include/generated/uapi/asm/errno.h \
  /root/edimax-native-build/linux/include/uapi/asm-generic/errno.h \
  /root/edimax-native-build/linux/include/uapi/asm-generic/errno-base.h \
  /root/edimax-native-build/linux/include/linux/args.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/jump_label.h \
    $(wildcard include/config/HAVE_JUMP_LABEL_HACK) \
  /root/edimax-native-build/linux/arch/x86/include/asm/nops.h \
  /root/edimax-native-build/linux/include/asm-generic/barrier.h \
  /root/edimax-native-build/linux/include/linux/stat.h \
  /root/edimax-native-build/linux/arch/x86/include/uapi/asm/stat.h \
  /root/edimax-native-build/linux/include/uapi/linux/stat.h \
  /root/edimax-native-build/linux/include/linux/time.h \
    $(wildcard include/config/POSIX_TIMERS) \
  /root/edimax-native-build/linux/include/linux/cache.h \
    $(wildcard include/config/ARCH_HAS_CACHE_LINE_SIZE) \
  /root/edimax-native-build/linux/include/uapi/linux/kernel.h \
  /root/edimax-native-build/linux/include/uapi/linux/sysinfo.h \
  /root/edimax-native-build/linux/include/vdso/cache.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/cache.h \
    $(wildcard include/config/X86_L1_CACHE_SHIFT) \
    $(wildcard include/config/X86_INTERNODE_CACHE_SHIFT) \
    $(wildcard include/config/X86_VSMP) \
  /root/edimax-native-build/linux/include/linux/math64.h \
    $(wildcard include/config/ARCH_SUPPORTS_INT128) \
  /root/edimax-native-build/linux/include/linux/math.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/div64.h \
  /root/edimax-native-build/linux/include/asm-generic/div64.h \
    $(wildcard include/config/CC_OPTIMIZE_FOR_PERFORMANCE) \
  /root/edimax-native-build/linux/include/vdso/math64.h \
  /root/edimax-native-build/linux/include/linux/time64.h \
  /root/edimax-native-build/linux/include/vdso/time64.h \
  /root/edimax-native-build/linux/include/uapi/linux/time.h \
  /root/edimax-native-build/linux/include/uapi/linux/time_types.h \
  /root/edimax-native-build/linux/include/linux/time32.h \
  /root/edimax-native-build/linux/include/linux/timex.h \
  /root/edimax-native-build/linux/include/uapi/linux/timex.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/timex.h \
    $(wildcard include/config/X86_TSC) \
  /root/edimax-native-build/linux/arch/x86/include/asm/processor.h \
    $(wildcard include/config/X86_VMX_FEATURE_NAMES) \
    $(wildcard include/config/X86_IOPL_IOPERM) \
    $(wildcard include/config/VM86) \
    $(wildcard include/config/X86_USER_SHADOW_STACK) \
    $(wildcard include/config/X86_DEBUG_FPU) \
    $(wildcard include/config/USE_X86_SEG_SUPPORT) \
    $(wildcard include/config/PARAVIRT_XXL) \
    $(wildcard include/config/CPU_SUP_AMD) \
    $(wildcard include/config/XEN) \
  /root/edimax-native-build/linux/arch/x86/include/asm/processor-flags.h \
    $(wildcard include/config/MITIGATION_PAGE_TABLE_ISOLATION) \
  /root/edimax-native-build/linux/arch/x86/include/uapi/asm/processor-flags.h \
  /root/edimax-native-build/linux/include/linux/mem_encrypt.h \
    $(wildcard include/config/ARCH_HAS_MEM_ENCRYPT) \
    $(wildcard include/config/AMD_MEM_ENCRYPT) \
  /root/edimax-native-build/linux/arch/x86/include/asm/mem_encrypt.h \
    $(wildcard include/config/X86_MEM_ENCRYPT) \
  /root/edimax-native-build/linux/include/linux/cc_platform.h \
    $(wildcard include/config/ARCH_HAS_CC_PLATFORM) \
  /root/edimax-native-build/linux/arch/x86/include/asm/math_emu.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/ptrace.h \
    $(wildcard include/config/PARAVIRT) \
    $(wildcard include/config/IA32_EMULATION) \
    $(wildcard include/config/X86_DEBUGCTLMSR) \
  /root/edimax-native-build/linux/arch/x86/include/asm/segment.h \
    $(wildcard include/config/XEN_PV) \
  /root/edimax-native-build/linux/arch/x86/include/asm/page_types.h \
    $(wildcard include/config/PHYSICAL_START) \
    $(wildcard include/config/PHYSICAL_ALIGN) \
    $(wildcard include/config/DYNAMIC_PHYSICAL_MASK) \
  /root/edimax-native-build/linux/include/vdso/page.h \
    $(wildcard include/config/PAGE_SHIFT) \
  /root/edimax-native-build/linux/arch/x86/include/asm/page_64_types.h \
    $(wildcard include/config/KASAN) \
    $(wildcard include/config/RANDOMIZE_BASE) \
  /root/edimax-native-build/linux/arch/x86/include/asm/kaslr.h \
    $(wildcard include/config/RANDOMIZE_MEMORY) \
  /root/edimax-native-build/linux/arch/x86/include/uapi/asm/ptrace.h \
  /root/edimax-native-build/linux/arch/x86/include/uapi/asm/ptrace-abi.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/paravirt_types.h \
    $(wildcard include/config/ZERO_CALL_USED_REGS) \
    $(wildcard include/config/PARAVIRT_DEBUG) \
  /root/edimax-native-build/linux/arch/x86/include/asm/desc_defs.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/pgtable_types.h \
    $(wildcard include/config/X86_INTEL_MEMORY_PROTECTION_KEYS) \
    $(wildcard include/config/X86_PAE) \
    $(wildcard include/config/MEM_SOFT_DIRTY) \
    $(wildcard include/config/HAVE_ARCH_USERFAULTFD_WP) \
    $(wildcard include/config/PGTABLE_LEVELS) \
    $(wildcard include/config/PROC_FS) \
  /root/edimax-native-build/linux/arch/x86/include/asm/pgtable_64_types.h \
    $(wildcard include/config/KMSAN) \
    $(wildcard include/config/DEBUG_KMAP_LOCAL_FORCE_MAP) \
  /root/edimax-native-build/linux/arch/x86/include/asm/sparsemem.h \
    $(wildcard include/config/SPARSEMEM) \
  /root/edimax-native-build/linux/arch/x86/include/asm/nospec-branch.h \
    $(wildcard include/config/CALL_THUNKS_DEBUG) \
    $(wildcard include/config/MITIGATION_CALL_DEPTH_TRACKING) \
    $(wildcard include/config/MITIGATION_IBPB_ENTRY) \
    $(wildcard include/config/BPF_JIT) \
  /root/edimax-native-build/linux/include/linux/static_key.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/cpufeatures.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/msr-index.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/unwind_hints.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/orc_types.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/percpu.h \
    $(wildcard include/config/CC_HAS_NAMED_AS) \
  /root/edimax-native-build/linux/include/asm-generic/percpu.h \
    $(wildcard include/config/DEBUG_PREEMPT) \
    $(wildcard include/config/HAVE_SETUP_PER_CPU_AREA) \
  /root/edimax-native-build/linux/include/linux/threads.h \
    $(wildcard include/config/BASE_SMALL) \
  /root/edimax-native-build/linux/include/linux/percpu-defs.h \
    $(wildcard include/config/ARCH_MODULE_NEEDS_WEAK_PER_CPU) \
    $(wildcard include/config/DEBUG_FORCE_WEAK_PER_CPU) \
  /root/edimax-native-build/linux/arch/x86/include/asm/asm-offsets.h \
  /root/edimax-native-build/linux/include/generated/asm-offsets.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/GEN-for-each-reg.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/proto.h \
  /root/edimax-native-build/linux/arch/x86/include/uapi/asm/ldt.h \
  /root/edimax-native-build/linux/arch/x86/include/uapi/asm/sigcontext.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/current.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/cpuid/api.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/cpuid/types.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/string.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/string_64.h \
    $(wildcard include/config/ARCH_HAS_UACCESS_FLUSHCACHE) \
  /root/edimax-native-build/linux/arch/x86/include/asm/page.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/page_64.h \
    $(wildcard include/config/DEBUG_VIRTUAL) \
    $(wildcard include/config/X86_VSYSCALL_EMULATION) \
  /root/edimax-native-build/linux/include/linux/kmsan-checks.h \
  /root/edimax-native-build/linux/include/linux/range.h \
  /root/edimax-native-build/linux/include/asm-generic/memory_model.h \
    $(wildcard include/config/FLATMEM) \
    $(wildcard include/config/SPARSEMEM_VMEMMAP) \
  /root/edimax-native-build/linux/include/linux/pfn.h \
  /root/edimax-native-build/linux/include/asm-generic/getorder.h \
  /root/edimax-native-build/linux/include/linux/log2.h \
    $(wildcard include/config/ARCH_HAS_ILOG2_U32) \
    $(wildcard include/config/ARCH_HAS_ILOG2_U64) \
  /root/edimax-native-build/linux/include/linux/bitops.h \
  /root/edimax-native-build/linux/include/linux/typecheck.h \
  /root/edimax-native-build/linux/include/asm-generic/bitops/generic-non-atomic.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/bitops.h \
    $(wildcard include/config/X86_CMOV) \
  /root/edimax-native-build/linux/arch/x86/include/asm/rmwcc.h \
  /root/edimax-native-build/linux/include/asm-generic/bitops/sched.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/arch_hweight.h \
  /root/edimax-native-build/linux/include/asm-generic/bitops/const_hweight.h \
  /root/edimax-native-build/linux/include/asm-generic/bitops/instrumented-atomic.h \
  /root/edimax-native-build/linux/include/linux/instrumented.h \
  /root/edimax-native-build/linux/include/asm-generic/bitops/instrumented-non-atomic.h \
    $(wildcard include/config/KCSAN_ASSUME_PLAIN_WRITES_ATOMIC) \
  /root/edimax-native-build/linux/include/asm-generic/bitops/instrumented-lock.h \
  /root/edimax-native-build/linux/include/asm-generic/bitops/le.h \
  /root/edimax-native-build/linux/include/asm-generic/bitops/ext2-atomic-setbit.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/special_insns.h \
  /root/edimax-native-build/linux/include/linux/errno.h \
  /root/edimax-native-build/linux/include/uapi/linux/errno.h \
  /root/edimax-native-build/linux/include/linux/irqflags.h \
    $(wildcard include/config/PROVE_LOCKING) \
    $(wildcard include/config/TRACE_IRQFLAGS) \
    $(wildcard include/config/PREEMPT_RT) \
    $(wildcard include/config/IRQSOFF_TRACER) \
    $(wildcard include/config/PREEMPT_TRACER) \
    $(wildcard include/config/DEBUG_IRQFLAGS) \
    $(wildcard include/config/TRACE_IRQFLAGS_SUPPORT) \
  /root/edimax-native-build/linux/include/linux/irqflags_types.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/irqflags.h \
    $(wildcard include/config/DEBUG_ENTRY) \
  /root/edimax-native-build/linux/arch/x86/include/asm/fpu/types.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/vmxfeatures.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/vdso/processor.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/shstk.h \
  /root/edimax-native-build/linux/include/linux/personality.h \
  /root/edimax-native-build/linux/include/uapi/linux/personality.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/tsc.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/cpufeature.h \
  /root/edimax-native-build/linux/arch/x86/include/generated/asm/cpufeaturemasks.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/msr.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/cpumask.h \
  /root/edimax-native-build/linux/include/linux/cpumask.h \
    $(wildcard include/config/FORCE_NR_CPUS) \
    $(wildcard include/config/HOTPLUG_CPU) \
    $(wildcard include/config/DEBUG_PER_CPU_MAPS) \
    $(wildcard include/config/CPUMASK_OFFSTACK) \
  /root/edimax-native-build/linux/include/linux/kernel.h \
    $(wildcard include/config/PREEMPT_VOLUNTARY_BUILD) \
    $(wildcard include/config/PREEMPT_DYNAMIC) \
    $(wildcard include/config/HAVE_PREEMPT_DYNAMIC_CALL) \
    $(wildcard include/config/HAVE_PREEMPT_DYNAMIC_KEY) \
    $(wildcard include/config/PREEMPT_) \
    $(wildcard include/config/DEBUG_ATOMIC_SLEEP) \
    $(wildcard include/config/MMU) \
  /root/edimax-native-build/linux/include/linux/align.h \
  /root/edimax-native-build/linux/include/vdso/align.h \
  /root/edimax-native-build/linux/include/linux/array_size.h \
  /root/edimax-native-build/linux/include/linux/hex.h \
  /root/edimax-native-build/linux/include/linux/kstrtox.h \
  /root/edimax-native-build/linux/include/linux/minmax.h \
  /root/edimax-native-build/linux/include/linux/sprintf.h \
  /root/edimax-native-build/linux/include/linux/static_call_types.h \
    $(wildcard include/config/HAVE_STATIC_CALL) \
  /root/edimax-native-build/linux/include/linux/trace_printk.h \
  /root/edimax-native-build/linux/include/linux/instruction_pointer.h \
  /root/edimax-native-build/linux/include/linux/util_macros.h \
    $(wildcard include/config/FOO_SUSPEND) \
  /root/edimax-native-build/linux/include/linux/wordpart.h \
  /root/edimax-native-build/linux/include/linux/bitmap.h \
  /root/edimax-native-build/linux/include/linux/find.h \
  /root/edimax-native-build/linux/include/linux/string.h \
    $(wildcard include/config/BINARY_PRINTF) \
    $(wildcard include/config/FORTIFY_SOURCE) \
  /root/edimax-native-build/linux/include/uapi/linux/string.h \
  /root/edimax-native-build/linux/include/linux/fortify-string.h \
    $(wildcard include/config/CC_HAS_KASAN_MEMINTRINSIC_PREFIX) \
    $(wildcard include/config/GENERIC_ENTRY) \
  /root/edimax-native-build/linux/include/linux/bitfield.h \
  /root/edimax-native-build/linux/include/linux/bug.h \
    $(wildcard include/config/BUG_ON_DATA_CORRUPTION) \
  /root/edimax-native-build/linux/include/linux/bitmap-str.h \
  /root/edimax-native-build/linux/include/linux/cpumask_types.h \
  /root/edimax-native-build/linux/include/linux/atomic.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/atomic.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/cmpxchg.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/cmpxchg_64.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/atomic64_64.h \
  /root/edimax-native-build/linux/include/linux/atomic/atomic-arch-fallback.h \
    $(wildcard include/config/GENERIC_ATOMIC64) \
  /root/edimax-native-build/linux/include/linux/atomic/atomic-long.h \
  /root/edimax-native-build/linux/include/linux/atomic/atomic-instrumented.h \
  /root/edimax-native-build/linux/include/linux/gfp_types.h \
    $(wildcard include/config/KASAN_HW_TAGS) \
    $(wildcard include/config/SLAB_OBJ_EXT) \
  /root/edimax-native-build/linux/include/linux/numa.h \
    $(wildcard include/config/NUMA_KEEP_MEMINFO) \
    $(wildcard include/config/NUMA) \
    $(wildcard include/config/HAVE_ARCH_NODE_DEV_GROUP) \
  /root/edimax-native-build/linux/include/linux/nodemask.h \
    $(wildcard include/config/HIGHMEM) \
  /root/edimax-native-build/linux/include/linux/nodemask_types.h \
    $(wildcard include/config/NODES_SHIFT) \
  /root/edimax-native-build/linux/include/linux/random.h \
    $(wildcard include/config/VMGENID) \
  /root/edimax-native-build/linux/include/uapi/linux/random.h \
  /root/edimax-native-build/linux/include/uapi/linux/ioctl.h \
  /root/edimax-native-build/linux/arch/x86/include/generated/uapi/asm/ioctl.h \
  /root/edimax-native-build/linux/include/asm-generic/ioctl.h \
  /root/edimax-native-build/linux/include/uapi/asm-generic/ioctl.h \
  /root/edimax-native-build/linux/include/linux/irqnr.h \
  /root/edimax-native-build/linux/include/uapi/linux/irqnr.h \
  /root/edimax-native-build/linux/arch/x86/include/uapi/asm/msr.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/shared/msr.h \
  /root/edimax-native-build/linux/include/linux/percpu.h \
    $(wildcard include/config/RANDOM_KMALLOC_CACHES) \
    $(wildcard include/config/PAGE_SIZE_4KB) \
    $(wildcard include/config/NEED_PER_CPU_PAGE_FIRST_CHUNK) \
  /root/edimax-native-build/linux/include/linux/alloc_tag.h \
    $(wildcard include/config/MEM_ALLOC_PROFILING_DEBUG) \
    $(wildcard include/config/MEM_ALLOC_PROFILING) \
    $(wildcard include/config/MEM_ALLOC_PROFILING_ENABLED_BY_DEFAULT) \
  /root/edimax-native-build/linux/include/linux/codetag.h \
    $(wildcard include/config/CODE_TAGGING) \
  /root/edimax-native-build/linux/include/linux/preempt.h \
    $(wildcard include/config/PREEMPT_COUNT) \
    $(wildcard include/config/TRACE_PREEMPT_TOGGLE) \
    $(wildcard include/config/PREEMPTION) \
    $(wildcard include/config/PREEMPT_NOTIFIERS) \
    $(wildcard include/config/PREEMPT_NONE) \
    $(wildcard include/config/PREEMPT_VOLUNTARY) \
    $(wildcard include/config/PREEMPT) \
    $(wildcard include/config/PREEMPT_LAZY) \
  /root/edimax-native-build/linux/arch/x86/include/asm/preempt.h \
  /root/edimax-native-build/linux/include/linux/smp.h \
    $(wildcard include/config/UP_LATE_INIT) \
    $(wildcard include/config/CSD_LOCK_WAIT_DEBUG) \
  /root/edimax-native-build/linux/include/linux/smp_types.h \
  /root/edimax-native-build/linux/include/linux/llist.h \
    $(wildcard include/config/ARCH_HAVE_NMI_SAFE_CMPXCHG) \
  /root/edimax-native-build/linux/include/linux/thread_info.h \
    $(wildcard include/config/THREAD_INFO_IN_TASK) \
    $(wildcard include/config/ARCH_HAS_PREEMPT_LAZY) \
    $(wildcard include/config/HAVE_ARCH_WITHIN_STACK_FRAMES) \
    $(wildcard include/config/SH) \
  /root/edimax-native-build/linux/include/linux/restart_block.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/thread_info.h \
    $(wildcard include/config/X86_FRED) \
    $(wildcard include/config/COMPAT) \
  /root/edimax-native-build/linux/include/asm-generic/thread_info_tif.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/smp.h \
    $(wildcard include/config/DEBUG_NMI_SELFTEST) \
  /root/edimax-native-build/linux/include/linux/mmdebug.h \
    $(wildcard include/config/DEBUG_VM) \
    $(wildcard include/config/DEBUG_VM_IRQSOFF) \
    $(wildcard include/config/DEBUG_VM_PGFLAGS) \
  /root/edimax-native-build/linux/include/linux/sched.h \
    $(wildcard include/config/VIRT_CPU_ACCOUNTING_NATIVE) \
    $(wildcard include/config/SCHED_INFO) \
    $(wildcard include/config/SCHEDSTATS) \
    $(wildcard include/config/SCHED_CORE) \
    $(wildcard include/config/FAIR_GROUP_SCHED) \
    $(wildcard include/config/RT_GROUP_SCHED) \
    $(wildcard include/config/RT_MUTEXES) \
    $(wildcard include/config/UCLAMP_TASK) \
    $(wildcard include/config/UCLAMP_BUCKETS_COUNT) \
    $(wildcard include/config/KMAP_LOCAL) \
    $(wildcard include/config/SCHED_CLASS_EXT) \
    $(wildcard include/config/CGROUP_SCHED) \
    $(wildcard include/config/CFS_BANDWIDTH) \
    $(wildcard include/config/BLK_DEV_IO_TRACE) \
    $(wildcard include/config/PREEMPT_RCU) \
    $(wildcard include/config/TASKS_RCU) \
    $(wildcard include/config/TASKS_TRACE_RCU) \
    $(wildcard include/config/MEMCG_V1) \
    $(wildcard include/config/LRU_GEN) \
    $(wildcard include/config/COMPAT_BRK) \
    $(wildcard include/config/CGROUPS) \
    $(wildcard include/config/BLK_CGROUP) \
    $(wildcard include/config/PSI) \
    $(wildcard include/config/PAGE_OWNER) \
    $(wildcard include/config/EVENTFD) \
    $(wildcard include/config/ARCH_HAS_CPU_PASID) \
    $(wildcard include/config/X86_BUS_LOCK_DETECT) \
    $(wildcard include/config/TASK_DELAY_ACCT) \
    $(wildcard include/config/STACKPROTECTOR) \
    $(wildcard include/config/ARCH_HAS_SCALED_CPUTIME) \
    $(wildcard include/config/VIRT_CPU_ACCOUNTING_GEN) \
    $(wildcard include/config/NO_HZ_FULL) \
    $(wildcard include/config/POSIX_CPUTIMERS) \
    $(wildcard include/config/POSIX_CPU_TIMERS_TASK_WORK) \
    $(wildcard include/config/KEYS) \
    $(wildcard include/config/SYSVIPC) \
    $(wildcard include/config/DETECT_HUNG_TASK) \
    $(wildcard include/config/IO_URING) \
    $(wildcard include/config/AUDIT) \
    $(wildcard include/config/AUDITSYSCALL) \
    $(wildcard include/config/DETECT_HUNG_TASK_BLOCKER) \
    $(wildcard include/config/UBSAN) \
    $(wildcard include/config/UBSAN_TRAP) \
    $(wildcard include/config/COMPACTION) \
    $(wildcard include/config/TASK_XACCT) \
    $(wildcard include/config/CPUSETS) \
    $(wildcard include/config/X86_CPU_RESCTRL) \
    $(wildcard include/config/FUTEX) \
    $(wildcard include/config/PERF_EVENTS) \
    $(wildcard include/config/NUMA_BALANCING) \
    $(wildcard include/config/RSEQ) \
    $(wildcard include/config/DEBUG_RSEQ) \
    $(wildcard include/config/SCHED_MM_CID) \
    $(wildcard include/config/FAULT_INJECTION) \
    $(wildcard include/config/LATENCYTOP) \
    $(wildcard include/config/FUNCTION_GRAPH_TRACER) \
    $(wildcard include/config/MEMCG) \
    $(wildcard include/config/UPROBES) \
    $(wildcard include/config/BCACHE) \
    $(wildcard include/config/VMAP_STACK) \
    $(wildcard include/config/SECURITY) \
    $(wildcard include/config/BPF_SYSCALL) \
    $(wildcard include/config/KSTACK_ERASE) \
    $(wildcard include/config/KSTACK_ERASE_METRICS) \
    $(wildcard include/config/RANDOMIZE_KSTACK_OFFSET) \
    $(wildcard include/config/X86_MCE) \
    $(wildcard include/config/KRETPROBES) \
    $(wildcard include/config/RETHOOK) \
    $(wildcard include/config/ARCH_HAS_PARANOID_L1D_FLUSH) \
    $(wildcard include/config/RV) \
    $(wildcard include/config/RV_PER_TASK_MONITORS) \
    $(wildcard include/config/USER_EVENTS) \
    $(wildcard include/config/UNWIND_USER) \
    $(wildcard include/config/SCHED_PROXY_EXEC) \
  /root/edimax-native-build/linux/include/uapi/linux/sched.h \
  /root/edimax-native-build/linux/include/linux/pid_types.h \
  /root/edimax-native-build/linux/include/linux/sem_types.h \
  /root/edimax-native-build/linux/include/linux/shm.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/shmparam.h \
  /root/edimax-native-build/linux/include/linux/kmsan_types.h \
  /root/edimax-native-build/linux/include/linux/mutex_types.h \
    $(wildcard include/config/MUTEX_SPIN_ON_OWNER) \
    $(wildcard include/config/DEBUG_MUTEXES) \
  /root/edimax-native-build/linux/include/linux/osq_lock.h \
  /root/edimax-native-build/linux/include/linux/spinlock_types.h \
  /root/edimax-native-build/linux/include/linux/rwlock_types.h \
  /root/edimax-native-build/linux/include/linux/plist_types.h \
  /root/edimax-native-build/linux/include/linux/hrtimer_types.h \
  /root/edimax-native-build/linux/include/linux/timerqueue_types.h \
  /root/edimax-native-build/linux/include/linux/rbtree_types.h \
  /root/edimax-native-build/linux/include/linux/timer_types.h \
  /root/edimax-native-build/linux/include/linux/seccomp_types.h \
    $(wildcard include/config/SECCOMP) \
  /root/edimax-native-build/linux/include/linux/refcount_types.h \
  /root/edimax-native-build/linux/include/linux/resource.h \
  /root/edimax-native-build/linux/include/uapi/linux/resource.h \
  /root/edimax-native-build/linux/arch/x86/include/generated/uapi/asm/resource.h \
  /root/edimax-native-build/linux/include/asm-generic/resource.h \
  /root/edimax-native-build/linux/include/uapi/asm-generic/resource.h \
  /root/edimax-native-build/linux/include/linux/latencytop.h \
  /root/edimax-native-build/linux/include/linux/sched/prio.h \
  /root/edimax-native-build/linux/include/linux/sched/types.h \
  /root/edimax-native-build/linux/include/linux/signal_types.h \
    $(wildcard include/config/OLD_SIGACTION) \
  /root/edimax-native-build/linux/include/uapi/linux/signal.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/signal.h \
  /root/edimax-native-build/linux/arch/x86/include/uapi/asm/signal.h \
  /root/edimax-native-build/linux/include/uapi/asm-generic/signal-defs.h \
  /root/edimax-native-build/linux/arch/x86/include/uapi/asm/siginfo.h \
  /root/edimax-native-build/linux/include/uapi/asm-generic/siginfo.h \
  /root/edimax-native-build/linux/include/linux/spinlock.h \
  /root/edimax-native-build/linux/include/linux/bottom_half.h \
  /root/edimax-native-build/linux/include/linux/lockdep.h \
    $(wildcard include/config/DEBUG_LOCKING_API_SELFTESTS) \
  /root/edimax-native-build/linux/arch/x86/include/generated/asm/mmiowb.h \
  /root/edimax-native-build/linux/include/asm-generic/mmiowb.h \
    $(wildcard include/config/MMIOWB) \
  /root/edimax-native-build/linux/arch/x86/include/asm/spinlock.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/paravirt.h \
    $(wildcard include/config/PARAVIRT_SPINLOCKS) \
  /root/edimax-native-build/linux/arch/x86/include/asm/frame.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/qspinlock.h \
  /root/edimax-native-build/linux/include/asm-generic/qspinlock.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/qrwlock.h \
  /root/edimax-native-build/linux/include/asm-generic/qrwlock.h \
  /root/edimax-native-build/linux/include/linux/rwlock.h \
  /root/edimax-native-build/linux/include/linux/spinlock_api_smp.h \
    $(wildcard include/config/INLINE_SPIN_LOCK) \
    $(wildcard include/config/INLINE_SPIN_LOCK_BH) \
    $(wildcard include/config/INLINE_SPIN_LOCK_IRQ) \
    $(wildcard include/config/INLINE_SPIN_LOCK_IRQSAVE) \
    $(wildcard include/config/INLINE_SPIN_TRYLOCK) \
    $(wildcard include/config/INLINE_SPIN_TRYLOCK_BH) \
    $(wildcard include/config/UNINLINE_SPIN_UNLOCK) \
    $(wildcard include/config/INLINE_SPIN_UNLOCK_BH) \
    $(wildcard include/config/INLINE_SPIN_UNLOCK_IRQ) \
    $(wildcard include/config/INLINE_SPIN_UNLOCK_IRQRESTORE) \
    $(wildcard include/config/GENERIC_LOCKBREAK) \
  /root/edimax-native-build/linux/include/linux/rwlock_api_smp.h \
    $(wildcard include/config/INLINE_READ_LOCK) \
    $(wildcard include/config/INLINE_WRITE_LOCK) \
    $(wildcard include/config/INLINE_READ_LOCK_BH) \
    $(wildcard include/config/INLINE_WRITE_LOCK_BH) \
    $(wildcard include/config/INLINE_READ_LOCK_IRQ) \
    $(wildcard include/config/INLINE_WRITE_LOCK_IRQ) \
    $(wildcard include/config/INLINE_READ_LOCK_IRQSAVE) \
    $(wildcard include/config/INLINE_WRITE_LOCK_IRQSAVE) \
    $(wildcard include/config/INLINE_READ_TRYLOCK) \
    $(wildcard include/config/INLINE_WRITE_TRYLOCK) \
    $(wildcard include/config/INLINE_READ_UNLOCK) \
    $(wildcard include/config/INLINE_WRITE_UNLOCK) \
    $(wildcard include/config/INLINE_READ_UNLOCK_BH) \
    $(wildcard include/config/INLINE_WRITE_UNLOCK_BH) \
    $(wildcard include/config/INLINE_READ_UNLOCK_IRQ) \
    $(wildcard include/config/INLINE_WRITE_UNLOCK_IRQ) \
    $(wildcard include/config/INLINE_READ_UNLOCK_IRQRESTORE) \
    $(wildcard include/config/INLINE_WRITE_UNLOCK_IRQRESTORE) \
  /root/edimax-native-build/linux/include/linux/syscall_user_dispatch_types.h \
  /root/edimax-native-build/linux/include/linux/mm_types_task.h \
    $(wildcard include/config/ARCH_WANT_BATCHED_UNMAP_TLB_FLUSH) \
  /root/edimax-native-build/linux/arch/x86/include/asm/tlbbatch.h \
  /root/edimax-native-build/linux/include/linux/netdevice_xmit.h \
    $(wildcard include/config/NET_EGRESS) \
    $(wildcard include/config/NET_ACT_MIRRED) \
    $(wildcard include/config/NF_DUP_NETDEV) \
  /root/edimax-native-build/linux/include/linux/task_io_accounting.h \
    $(wildcard include/config/TASK_IO_ACCOUNTING) \
  /root/edimax-native-build/linux/include/linux/posix-timers_types.h \
  /root/edimax-native-build/linux/include/uapi/linux/rseq.h \
  /root/edimax-native-build/linux/include/linux/seqlock_types.h \
  /root/edimax-native-build/linux/include/linux/kcsan.h \
  /root/edimax-native-build/linux/include/linux/rv.h \
    $(wildcard include/config/RV_LTL_MONITOR) \
    $(wildcard include/config/RV_REACTORS) \
  /root/edimax-native-build/linux/include/linux/uidgid_types.h \
  /root/edimax-native-build/linux/include/linux/tracepoint-defs.h \
  /root/edimax-native-build/linux/include/linux/unwind_deferred_types.h \
  /root/edimax-native-build/linux/arch/x86/include/generated/asm/kmap_size.h \
  /root/edimax-native-build/linux/include/asm-generic/kmap_size.h \
    $(wildcard include/config/DEBUG_KMAP_LOCAL) \
  /root/edimax-native-build/linux/include/generated/rq-offsets.h \
  /root/edimax-native-build/linux/include/linux/sched/ext.h \
    $(wildcard include/config/EXT_GROUP_SCHED) \
  /root/edimax-native-build/linux/include/vdso/time32.h \
  /root/edimax-native-build/linux/include/vdso/time.h \
  /root/edimax-native-build/linux/include/linux/uidgid.h \
    $(wildcard include/config/MULTIUSER) \
    $(wildcard include/config/USER_NS) \
  /root/edimax-native-build/linux/include/linux/highuid.h \
  /root/edimax-native-build/linux/include/linux/buildid.h \
    $(wildcard include/config/VMCORE_INFO) \
  /root/edimax-native-build/linux/include/linux/kmod.h \
  /root/edimax-native-build/linux/include/linux/umh.h \
  /root/edimax-native-build/linux/include/linux/gfp.h \
    $(wildcard include/config/ZONE_DMA) \
    $(wildcard include/config/ZONE_DMA32) \
    $(wildcard include/config/ZONE_DEVICE) \
    $(wildcard include/config/CONTIG_ALLOC) \
  /root/edimax-native-build/linux/include/linux/mmzone.h \
    $(wildcard include/config/ARCH_FORCE_MAX_ORDER) \
    $(wildcard include/config/PAGE_BLOCK_MAX_ORDER) \
    $(wildcard include/config/CMA) \
    $(wildcard include/config/MEMORY_ISOLATION) \
    $(wildcard include/config/ZSMALLOC) \
    $(wildcard include/config/UNACCEPTED_MEMORY) \
    $(wildcard include/config/IOMMU_SUPPORT) \
    $(wildcard include/config/SWAP) \
    $(wildcard include/config/HUGETLB_PAGE) \
    $(wildcard include/config/TRANSPARENT_HUGEPAGE) \
    $(wildcard include/config/LRU_GEN_STATS) \
    $(wildcard include/config/LRU_GEN_WALKS_MMU) \
    $(wildcard include/config/MEMORY_FAILURE) \
    $(wildcard include/config/PAGE_EXTENSION) \
    $(wildcard include/config/DEFERRED_STRUCT_PAGE_INIT) \
    $(wildcard include/config/HAVE_MEMORYLESS_NODES) \
    $(wildcard include/config/SPARSEMEM_EXTREME) \
    $(wildcard include/config/SPARSEMEM_VMEMMAP_PREINIT) \
    $(wildcard include/config/HAVE_ARCH_PFN_VALID) \
  /root/edimax-native-build/linux/include/linux/list_nulls.h \
  /root/edimax-native-build/linux/include/linux/wait.h \
  /root/edimax-native-build/linux/include/linux/seqlock.h \
    $(wildcard include/config/CC_IS_GCC) \
    $(wildcard include/config/GCC_VERSION) \
    $(wildcard include/config/UBSAN_ALIGNMENT) \
  /root/edimax-native-build/linux/include/linux/mutex.h \
  /root/edimax-native-build/linux/include/linux/debug_locks.h \
  /root/edimax-native-build/linux/include/linux/pageblock-flags.h \
    $(wildcard include/config/HUGETLB_PAGE_SIZE_VARIABLE) \
  /root/edimax-native-build/linux/include/linux/page-flags-layout.h \
  /root/edimax-native-build/linux/include/generated/bounds.h \
  /root/edimax-native-build/linux/include/linux/mm_types.h \
    $(wildcard include/config/HAVE_ALIGNED_STRUCT_PAGE) \
    $(wildcard include/config/HUGETLB_PMD_PAGE_TABLE_SHARING) \
    $(wildcard include/config/SLAB_FREELIST_HARDENED) \
    $(wildcard include/config/USERFAULTFD) \
    $(wildcard include/config/ANON_VMA_NAME) \
    $(wildcard include/config/PER_VMA_LOCK) \
    $(wildcard include/config/HAVE_ARCH_COMPAT_MMAP_BASES) \
    $(wildcard include/config/MEMBARRIER) \
    $(wildcard include/config/FUTEX_PRIVATE_HASH) \
    $(wildcard include/config/ARCH_HAS_ELF_CORE_EFLAGS) \
    $(wildcard include/config/AIO) \
    $(wildcard include/config/MMU_NOTIFIER) \
    $(wildcard include/config/SPLIT_PMD_PTLOCKS) \
    $(wildcard include/config/IOMMU_MM_DATA) \
    $(wildcard include/config/KSM) \
    $(wildcard include/config/MM_ID) \
    $(wildcard include/config/CORE_DUMP_DEFAULT_ELF_HEADERS) \
  /root/edimax-native-build/linux/include/linux/auxvec.h \
  /root/edimax-native-build/linux/include/uapi/linux/auxvec.h \
  /root/edimax-native-build/linux/arch/x86/include/uapi/asm/auxvec.h \
  /root/edimax-native-build/linux/include/linux/kref.h \
  /root/edimax-native-build/linux/include/linux/refcount.h \
  /root/edimax-native-build/linux/include/linux/rbtree.h \
  /root/edimax-native-build/linux/include/linux/rcupdate.h \
    $(wildcard include/config/TINY_RCU) \
    $(wildcard include/config/RCU_STRICT_GRACE_PERIOD) \
    $(wildcard include/config/RCU_LAZY) \
    $(wildcard include/config/RCU_STALL_COMMON) \
    $(wildcard include/config/VIRT_XFER_TO_GUEST_WORK) \
    $(wildcard include/config/RCU_NOCB_CPU) \
    $(wildcard include/config/TASKS_RCU_GENERIC) \
    $(wildcard include/config/TASKS_RUDE_RCU) \
    $(wildcard include/config/TREE_RCU) \
    $(wildcard include/config/DEBUG_OBJECTS_RCU_HEAD) \
    $(wildcard include/config/PROVE_RCU) \
    $(wildcard include/config/ARCH_WEAK_RELEASE_ACQUIRE) \
  /root/edimax-native-build/linux/include/linux/context_tracking_irq.h \
    $(wildcard include/config/CONTEXT_TRACKING_IDLE) \
  /root/edimax-native-build/linux/include/linux/rcutree.h \
  /root/edimax-native-build/linux/include/linux/maple_tree.h \
    $(wildcard include/config/MAPLE_RCU_DISABLED) \
    $(wildcard include/config/DEBUG_MAPLE_TREE) \
  /root/edimax-native-build/linux/include/linux/rwsem.h \
    $(wildcard include/config/RWSEM_SPIN_ON_OWNER) \
    $(wildcard include/config/DEBUG_RWSEMS) \
  /root/edimax-native-build/linux/include/linux/completion.h \
  /root/edimax-native-build/linux/include/linux/swait.h \
  /root/edimax-native-build/linux/include/linux/uprobes.h \
  /root/edimax-native-build/linux/include/linux/timer.h \
    $(wildcard include/config/DEBUG_OBJECTS_TIMERS) \
  /root/edimax-native-build/linux/include/linux/ktime.h \
  /root/edimax-native-build/linux/include/linux/jiffies.h \
  /root/edimax-native-build/linux/include/vdso/jiffies.h \
  /root/edimax-native-build/linux/include/generated/timeconst.h \
  /root/edimax-native-build/linux/include/vdso/ktime.h \
  /root/edimax-native-build/linux/include/linux/timekeeping.h \
    $(wildcard include/config/POSIX_AUX_CLOCKS) \
    $(wildcard include/config/GENERIC_CMOS_UPDATE) \
  /root/edimax-native-build/linux/include/linux/clocksource_ids.h \
  /root/edimax-native-build/linux/include/linux/debugobjects.h \
    $(wildcard include/config/DEBUG_OBJECTS) \
    $(wildcard include/config/DEBUG_OBJECTS_FREE) \
  /root/edimax-native-build/linux/arch/x86/include/asm/uprobes.h \
  /root/edimax-native-build/linux/include/linux/notifier.h \
  /root/edimax-native-build/linux/include/linux/srcu.h \
    $(wildcard include/config/TINY_SRCU) \
    $(wildcard include/config/NEED_SRCU_NMI_SAFE) \
  /root/edimax-native-build/linux/include/linux/workqueue.h \
    $(wildcard include/config/DEBUG_OBJECTS_WORK) \
    $(wildcard include/config/FREEZER) \
    $(wildcard include/config/WQ_WATCHDOG) \
  /root/edimax-native-build/linux/include/linux/workqueue_types.h \
  /root/edimax-native-build/linux/include/linux/rcu_segcblist.h \
  /root/edimax-native-build/linux/include/linux/srcutree.h \
  /root/edimax-native-build/linux/include/linux/rcu_node_tree.h \
    $(wildcard include/config/RCU_FANOUT) \
    $(wildcard include/config/RCU_FANOUT_LEAF) \
  /root/edimax-native-build/linux/include/linux/percpu_counter.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/mmu.h \
    $(wildcard include/config/MODIFY_LDT_SYSCALL) \
    $(wildcard include/config/ADDRESS_MASKING) \
    $(wildcard include/config/BROADCAST_TLB_FLUSH) \
  /root/edimax-native-build/linux/include/linux/page-flags.h \
    $(wildcard include/config/PAGE_IDLE_FLAG) \
    $(wildcard include/config/ARCH_USES_PG_ARCH_2) \
    $(wildcard include/config/ARCH_USES_PG_ARCH_3) \
    $(wildcard include/config/MIGRATION) \
    $(wildcard include/config/HUGETLB_PAGE_OPTIMIZE_VMEMMAP) \
  /root/edimax-native-build/linux/include/linux/local_lock.h \
  /root/edimax-native-build/linux/include/linux/local_lock_internal.h \
  /root/edimax-native-build/linux/include/linux/zswap.h \
    $(wildcard include/config/ZSWAP) \
  /root/edimax-native-build/linux/include/linux/memory_hotplug.h \
    $(wildcard include/config/ARCH_HAS_ADD_PAGES) \
    $(wildcard include/config/MEMORY_HOTREMOVE) \
  /root/edimax-native-build/linux/arch/x86/include/generated/asm/mmzone.h \
  /root/edimax-native-build/linux/include/asm-generic/mmzone.h \
  /root/edimax-native-build/linux/include/linux/topology.h \
    $(wildcard include/config/USE_PERCPU_NUMA_NODE_ID) \
    $(wildcard include/config/SCHED_SMT) \
    $(wildcard include/config/GENERIC_ARCH_TOPOLOGY) \
  /root/edimax-native-build/linux/include/linux/arch_topology.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/topology.h \
    $(wildcard include/config/X86_LOCAL_APIC) \
    $(wildcard include/config/SCHED_MC_PRIO) \
  /root/edimax-native-build/linux/arch/x86/include/asm/mpspec.h \
    $(wildcard include/config/EISA) \
    $(wildcard include/config/X86_MPPARSE) \
  /root/edimax-native-build/linux/arch/x86/include/asm/mpspec_def.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/x86_init.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/apicdef.h \
  /root/edimax-native-build/linux/include/asm-generic/topology.h \
  /root/edimax-native-build/linux/include/linux/cpu_smt.h \
    $(wildcard include/config/HOTPLUG_SMT) \
  /root/edimax-native-build/linux/include/linux/sysctl.h \
    $(wildcard include/config/SYSCTL) \
  /root/edimax-native-build/linux/include/uapi/linux/sysctl.h \
  /root/edimax-native-build/linux/include/linux/elf.h \
    $(wildcard include/config/ARCH_HAVE_EXTRA_ELF_NOTES) \
    $(wildcard include/config/ARCH_USE_GNU_PROPERTY) \
    $(wildcard include/config/ARCH_HAVE_ELF_PROT) \
  /root/edimax-native-build/linux/arch/x86/include/asm/elf.h \
    $(wildcard include/config/X86_X32_ABI) \
  /root/edimax-native-build/linux/arch/x86/include/asm/ia32.h \
  /root/edimax-native-build/linux/include/linux/compat.h \
    $(wildcard include/config/ARCH_HAS_SYSCALL_WRAPPER) \
    $(wildcard include/config/COMPAT_OLD_SIGACTION) \
    $(wildcard include/config/HARDENED_USERCOPY) \
    $(wildcard include/config/ODD_RT_SIGACTION) \
  /root/edimax-native-build/linux/include/linux/sem.h \
  /root/edimax-native-build/linux/include/uapi/linux/sem.h \
  /root/edimax-native-build/linux/include/linux/ipc.h \
  /root/edimax-native-build/linux/include/linux/rhashtable-types.h \
  /root/edimax-native-build/linux/include/uapi/linux/ipc.h \
  /root/edimax-native-build/linux/arch/x86/include/generated/uapi/asm/ipcbuf.h \
  /root/edimax-native-build/linux/include/uapi/asm-generic/ipcbuf.h \
  /root/edimax-native-build/linux/arch/x86/include/uapi/asm/sembuf.h \
  /root/edimax-native-build/linux/include/linux/socket.h \
  /root/edimax-native-build/linux/arch/x86/include/generated/uapi/asm/socket.h \
  /root/edimax-native-build/linux/include/uapi/asm-generic/socket.h \
  /root/edimax-native-build/linux/arch/x86/include/generated/uapi/asm/sockios.h \
  /root/edimax-native-build/linux/include/uapi/asm-generic/sockios.h \
  /root/edimax-native-build/linux/include/uapi/linux/sockios.h \
  /root/edimax-native-build/linux/include/linux/uio.h \
    $(wildcard include/config/ARCH_HAS_COPY_MC) \
  /root/edimax-native-build/linux/include/linux/ucopysize.h \
    $(wildcard include/config/HARDENED_USERCOPY_DEFAULT_ON) \
  /root/edimax-native-build/linux/include/uapi/linux/uio.h \
  /root/edimax-native-build/linux/include/uapi/linux/socket.h \
  /root/edimax-native-build/linux/include/uapi/linux/if.h \
  /root/edimax-native-build/linux/include/uapi/linux/libc-compat.h \
  /root/edimax-native-build/linux/include/uapi/linux/hdlc/ioctl.h \
  /root/edimax-native-build/linux/include/linux/fs.h \
    $(wildcard include/config/FANOTIFY_ACCESS_PERMISSIONS) \
    $(wildcard include/config/READ_ONLY_THP_FOR_FS) \
    $(wildcard include/config/FS_POSIX_ACL) \
    $(wildcard include/config/CGROUP_WRITEBACK) \
    $(wildcard include/config/IMA) \
    $(wildcard include/config/FILE_LOCKING) \
    $(wildcard include/config/FSNOTIFY) \
    $(wildcard include/config/EPOLL) \
    $(wildcard include/config/UNICODE) \
    $(wildcard include/config/FS_ENCRYPTION) \
    $(wildcard include/config/FS_VERITY) \
    $(wildcard include/config/QUOTA) \
    $(wildcard include/config/FS_DAX) \
    $(wildcard include/config/BLOCK) \
  /root/edimax-native-build/linux/include/linux/vfsdebug.h \
    $(wildcard include/config/DEBUG_VFS) \
  /root/edimax-native-build/linux/include/linux/wait_bit.h \
  /root/edimax-native-build/linux/include/linux/kdev_t.h \
  /root/edimax-native-build/linux/include/uapi/linux/kdev_t.h \
  /root/edimax-native-build/linux/include/linux/dcache.h \
  /root/edimax-native-build/linux/include/linux/rculist.h \
    $(wildcard include/config/PROVE_RCU_LIST) \
  /root/edimax-native-build/linux/include/linux/rculist_bl.h \
  /root/edimax-native-build/linux/include/linux/list_bl.h \
  /root/edimax-native-build/linux/include/linux/bit_spinlock.h \
  /root/edimax-native-build/linux/include/linux/lockref.h \
    $(wildcard include/config/ARCH_USE_CMPXCHG_LOCKREF) \
  /root/edimax-native-build/linux/include/linux/stringhash.h \
    $(wildcard include/config/DCACHE_WORD_ACCESS) \
  /root/edimax-native-build/linux/include/linux/hash.h \
    $(wildcard include/config/HAVE_ARCH_HASH) \
  /root/edimax-native-build/linux/include/linux/path.h \
  /root/edimax-native-build/linux/include/linux/list_lru.h \
  /root/edimax-native-build/linux/include/linux/shrinker.h \
    $(wildcard include/config/SHRINKER_DEBUG) \
  /root/edimax-native-build/linux/include/linux/xarray.h \
    $(wildcard include/config/XARRAY_MULTI) \
  /root/edimax-native-build/linux/include/linux/sched/mm.h \
    $(wildcard include/config/MMU_LAZY_TLB_REFCOUNT) \
    $(wildcard include/config/ARCH_HAS_MEMBARRIER_CALLBACKS) \
    $(wildcard include/config/ARCH_HAS_SYNC_CORE_BEFORE_USERMODE) \
  /root/edimax-native-build/linux/include/linux/sync_core.h \
    $(wildcard include/config/ARCH_HAS_PREPARE_SYNC_CORE_CMD) \
  /root/edimax-native-build/linux/arch/x86/include/asm/sync_core.h \
  /root/edimax-native-build/linux/include/linux/sched/coredump.h \
  /root/edimax-native-build/linux/include/linux/radix-tree.h \
  /root/edimax-native-build/linux/include/linux/pid.h \
  /root/edimax-native-build/linux/include/linux/capability.h \
  /root/edimax-native-build/linux/include/uapi/linux/capability.h \
  /root/edimax-native-build/linux/include/linux/semaphore.h \
  /root/edimax-native-build/linux/include/linux/fcntl.h \
    $(wildcard include/config/ARCH_32BIT_OFF_T) \
  /root/edimax-native-build/linux/include/uapi/linux/fcntl.h \
  /root/edimax-native-build/linux/arch/x86/include/generated/uapi/asm/fcntl.h \
  /root/edimax-native-build/linux/include/uapi/asm-generic/fcntl.h \
  /root/edimax-native-build/linux/include/uapi/linux/openat2.h \
  /root/edimax-native-build/linux/include/linux/migrate_mode.h \
  /root/edimax-native-build/linux/include/linux/percpu-rwsem.h \
  /root/edimax-native-build/linux/include/linux/rcuwait.h \
  /root/edimax-native-build/linux/include/linux/sched/signal.h \
    $(wildcard include/config/SCHED_AUTOGROUP) \
    $(wildcard include/config/BSD_PROCESS_ACCT) \
    $(wildcard include/config/TASKSTATS) \
    $(wildcard include/config/STACK_GROWSUP) \
  /root/edimax-native-build/linux/include/linux/signal.h \
    $(wildcard include/config/DYNAMIC_SIGFRAME) \
  /root/edimax-native-build/linux/include/linux/sched/jobctl.h \
  /root/edimax-native-build/linux/include/linux/sched/task.h \
    $(wildcard include/config/HAVE_EXIT_THREAD) \
    $(wildcard include/config/ARCH_WANTS_DYNAMIC_TASK_STRUCT) \
    $(wildcard include/config/HAVE_ARCH_THREAD_STRUCT_WHITELIST) \
  /root/edimax-native-build/linux/include/linux/uaccess.h \
    $(wildcard include/config/ARCH_HAS_SUBPAGE_FAULTS) \
  /root/edimax-native-build/linux/include/linux/fault-inject-usercopy.h \
    $(wildcard include/config/FAULT_INJECTION_USERCOPY) \
  /root/edimax-native-build/linux/include/linux/nospec.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/uaccess.h \
    $(wildcard include/config/CC_HAS_ASM_GOTO_OUTPUT) \
    $(wildcard include/config/CC_HAS_ASM_GOTO_TIED_OUTPUT) \
    $(wildcard include/config/X86_INTEL_USERCOPY) \
  /root/edimax-native-build/linux/include/linux/mmap_lock.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/smap.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/extable.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/tlbflush.h \
  /root/edimax-native-build/linux/include/linux/mmu_notifier.h \
  /root/edimax-native-build/linux/include/linux/interval_tree.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/invpcid.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/pti.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/pgtable.h \
    $(wildcard include/config/DEBUG_WX) \
    $(wildcard include/config/HAVE_ARCH_TRANSPARENT_HUGEPAGE_PUD) \
    $(wildcard include/config/ARCH_SUPPORTS_PMD_PFNMAP) \
    $(wildcard include/config/ARCH_SUPPORTS_PUD_PFNMAP) \
    $(wildcard include/config/HAVE_ARCH_SOFT_DIRTY) \
    $(wildcard include/config/ARCH_ENABLE_THP_MIGRATION) \
    $(wildcard include/config/PAGE_TABLE_CHECK) \
    $(wildcard include/config/X86_SGX) \
  /root/edimax-native-build/linux/arch/x86/include/asm/pkru.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/fpu/api.h \
    $(wildcard include/config/MATH_EMULATION) \
  /root/edimax-native-build/linux/arch/x86/include/asm/coco.h \
  /root/edimax-native-build/linux/include/asm-generic/pgtable_uffd.h \
  /root/edimax-native-build/linux/include/linux/page_table_check.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/pgtable_64.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/fixmap.h \
    $(wildcard include/config/PROVIDE_OHCI1394_DMA_INIT) \
    $(wildcard include/config/X86_IO_APIC) \
    $(wildcard include/config/PCI_MMCONFIG) \
    $(wildcard include/config/ACPI_APEI_GHES) \
    $(wildcard include/config/INTEL_TXT) \
  /root/edimax-native-build/linux/arch/x86/include/uapi/asm/vsyscall.h \
  /root/edimax-native-build/linux/include/asm-generic/fixmap.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/pgtable-invert.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/uaccess_64.h \
  /root/edimax-native-build/linux/include/asm-generic/access_ok.h \
    $(wildcard include/config/ALTERNATE_USER_ADDRESS_SPACE) \
  /root/edimax-native-build/linux/include/linux/cred.h \
  /root/edimax-native-build/linux/include/linux/key.h \
    $(wildcard include/config/KEY_NOTIFICATIONS) \
    $(wildcard include/config/NET) \
  /root/edimax-native-build/linux/include/linux/assoc_array.h \
    $(wildcard include/config/ASSOCIATIVE_ARRAY) \
  /root/edimax-native-build/linux/include/linux/sched/user.h \
    $(wildcard include/config/VFIO_PCI_ZDEV_KVM) \
    $(wildcard include/config/IOMMUFD) \
    $(wildcard include/config/SECRETMEM) \
    $(wildcard include/config/WATCH_QUEUE) \
  /root/edimax-native-build/linux/include/linux/ratelimit.h \
  /root/edimax-native-build/linux/include/linux/posix-timers.h \
  /root/edimax-native-build/linux/include/linux/alarmtimer.h \
    $(wildcard include/config/RTC_CLASS) \
  /root/edimax-native-build/linux/include/linux/hrtimer.h \
    $(wildcard include/config/HIGH_RES_TIMERS) \
    $(wildcard include/config/TIME_LOW_RES) \
    $(wildcard include/config/TIMERFD) \
  /root/edimax-native-build/linux/include/linux/hrtimer_defs.h \
  /root/edimax-native-build/linux/include/linux/timerqueue.h \
  /root/edimax-native-build/linux/include/linux/rcuref.h \
  /root/edimax-native-build/linux/include/linux/rcu_sync.h \
  /root/edimax-native-build/linux/include/linux/delayed_call.h \
  /root/edimax-native-build/linux/include/linux/uuid.h \
  /root/edimax-native-build/linux/include/linux/errseq.h \
  /root/edimax-native-build/linux/include/linux/ioprio.h \
  /root/edimax-native-build/linux/include/linux/sched/rt.h \
  /root/edimax-native-build/linux/include/linux/iocontext.h \
    $(wildcard include/config/BLK_ICQ) \
  /root/edimax-native-build/linux/include/uapi/linux/ioprio.h \
  /root/edimax-native-build/linux/include/linux/fs_types.h \
  /root/edimax-native-build/linux/include/linux/mount.h \
  /root/edimax-native-build/linux/include/linux/mnt_idmapping.h \
  /root/edimax-native-build/linux/include/linux/slab.h \
    $(wildcard include/config/FAILSLAB) \
    $(wildcard include/config/KFENCE) \
    $(wildcard include/config/SLUB_TINY) \
    $(wildcard include/config/SLUB_DEBUG) \
    $(wildcard include/config/SLAB_BUCKETS) \
    $(wildcard include/config/KVFREE_RCU_BATCHED) \
  /root/edimax-native-build/linux/include/linux/percpu-refcount.h \
  /root/edimax-native-build/linux/include/linux/kasan.h \
    $(wildcard include/config/KASAN_STACK) \
    $(wildcard include/config/KASAN_VMALLOC) \
  /root/edimax-native-build/linux/include/linux/kasan-enabled.h \
    $(wildcard include/config/ARCH_DEFER_KASAN) \
  /root/edimax-native-build/linux/include/linux/kasan-tags.h \
  /root/edimax-native-build/linux/include/linux/rw_hint.h \
  /root/edimax-native-build/linux/include/linux/file_ref.h \
  /root/edimax-native-build/linux/include/linux/unicode.h \
  /root/edimax-native-build/linux/include/uapi/linux/fs.h \
  /root/edimax-native-build/linux/include/linux/quota.h \
    $(wildcard include/config/QUOTA_NETLINK_INTERFACE) \
  /root/edimax-native-build/linux/include/uapi/linux/dqblk_xfs.h \
  /root/edimax-native-build/linux/include/linux/dqblk_v1.h \
  /root/edimax-native-build/linux/include/linux/dqblk_v2.h \
  /root/edimax-native-build/linux/include/linux/dqblk_qtree.h \
  /root/edimax-native-build/linux/include/linux/projid.h \
  /root/edimax-native-build/linux/include/uapi/linux/quota.h \
  /root/edimax-native-build/linux/include/uapi/linux/aio_abi.h \
  /root/edimax-native-build/linux/include/uapi/linux/unistd.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/unistd.h \
  /root/edimax-native-build/linux/arch/x86/include/uapi/asm/unistd.h \
  /root/edimax-native-build/linux/arch/x86/include/generated/uapi/asm/unistd_64.h \
  /root/edimax-native-build/linux/arch/x86/include/generated/asm/unistd_64_x32.h \
  /root/edimax-native-build/linux/arch/x86/include/generated/asm/unistd_32_ia32.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/compat.h \
  /root/edimax-native-build/linux/include/linux/sched/task_stack.h \
    $(wildcard include/config/DEBUG_STACK_USAGE) \
  /root/edimax-native-build/linux/include/uapi/linux/magic.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/user32.h \
  /root/edimax-native-build/linux/include/asm-generic/compat.h \
    $(wildcard include/config/COMPAT_FOR_U64_ALIGNMENT) \
  /root/edimax-native-build/linux/arch/x86/include/asm/syscall_wrapper.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/user.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/user_64.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/fsgsbase.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/vdso.h \
  /root/edimax-native-build/linux/include/uapi/linux/elf.h \
  /root/edimax-native-build/linux/include/uapi/linux/elf-em.h \
  /root/edimax-native-build/linux/include/linux/kobject.h \
    $(wildcard include/config/UEVENT_HELPER) \
    $(wildcard include/config/DEBUG_KOBJECT_RELEASE) \
  /root/edimax-native-build/linux/include/linux/sysfs.h \
  /root/edimax-native-build/linux/include/linux/kernfs.h \
    $(wildcard include/config/KERNFS) \
  /root/edimax-native-build/linux/include/linux/idr.h \
  /root/edimax-native-build/linux/include/linux/kobject_ns.h \
  /root/edimax-native-build/linux/include/linux/moduleparam.h \
    $(wildcard include/config/ALPHA) \
    $(wildcard include/config/PPC64) \
  /root/edimax-native-build/linux/include/linux/rbtree_latch.h \
  /root/edimax-native-build/linux/include/linux/error-injection.h \
  /root/edimax-native-build/linux/include/asm-generic/error-injection.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/module.h \
    $(wildcard include/config/UNWINDER_ORC) \
  /root/edimax-native-build/linux/include/asm-generic/module.h \
    $(wildcard include/config/HAVE_MOD_ARCH_SPECIFIC) \
  /root/edimax-native-build/linux/include/linux/debugfs.h \
    $(wildcard include/config/DEBUG_FS) \
  /root/edimax-native-build/linux/include/linux/seq_file.h \
  /root/edimax-native-build/linux/include/linux/string_helpers.h \
  /root/edimax-native-build/linux/include/linux/ctype.h \
  /root/edimax-native-build/linux/include/linux/string_choices.h \
  /root/edimax-native-build/linux/include/linux/netdevice.h \
    $(wildcard include/config/DCB) \
    $(wildcard include/config/HYPERV_NET) \
    $(wildcard include/config/WLAN) \
    $(wildcard include/config/AX25) \
    $(wildcard include/config/MAC80211_MESH) \
    $(wildcard include/config/NET_IPIP) \
    $(wildcard include/config/NET_IPGRE) \
    $(wildcard include/config/IPV6_SIT) \
    $(wildcard include/config/IPV6_TUNNEL) \
    $(wildcard include/config/NETPOLL) \
    $(wildcard include/config/XDP_SOCKETS) \
    $(wildcard include/config/BQL) \
    $(wildcard include/config/XPS) \
    $(wildcard include/config/RFS_ACCEL) \
    $(wildcard include/config/FCOE) \
    $(wildcard include/config/XFRM_OFFLOAD) \
    $(wildcard include/config/NET_POLL_CONTROLLER) \
    $(wildcard include/config/LIBFCOE) \
    $(wildcard include/config/NET_SHAPER) \
    $(wildcard include/config/NETFILTER_EGRESS) \
    $(wildcard include/config/NET_XGRESS) \
    $(wildcard include/config/WIRELESS_EXT) \
    $(wildcard include/config/NET_L3_MASTER_DEV) \
    $(wildcard include/config/IPV6) \
    $(wildcard include/config/TLS_DEVICE) \
    $(wildcard include/config/VLAN_8021Q) \
    $(wildcard include/config/NET_DSA) \
    $(wildcard include/config/TIPC) \
    $(wildcard include/config/ATALK) \
    $(wildcard include/config/CFG80211) \
    $(wildcard include/config/IEEE802154) \
    $(wildcard include/config/6LOWPAN) \
    $(wildcard include/config/MPLS_ROUTING) \
    $(wildcard include/config/MCTP) \
    $(wildcard include/config/INET_PSP) \
    $(wildcard include/config/NETFILTER_INGRESS) \
    $(wildcard include/config/NET_SCHED) \
    $(wildcard include/config/PCPU_DEV_REFCNT) \
    $(wildcard include/config/GARP) \
    $(wildcard include/config/MRP) \
    $(wildcard include/config/NET_DROP_MONITOR) \
    $(wildcard include/config/CGROUP_NET_PRIO) \
    $(wildcard include/config/MACSEC) \
    $(wildcard include/config/DPLL) \
    $(wildcard include/config/PAGE_POOL) \
    $(wildcard include/config/DIMLIB) \
    $(wildcard include/config/RPS) \
    $(wildcard include/config/NET_FLOW_LIMIT) \
    $(wildcard include/config/NET_DEV_REFCNT_TRACKER) \
    $(wildcard include/config/ETHTOOL_NETLINK) \
  /root/edimax-native-build/linux/include/linux/delay.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/delay.h \
  /root/edimax-native-build/linux/include/asm-generic/delay.h \
  /root/edimax-native-build/linux/include/linux/prefetch.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/local.h \
  /root/edimax-native-build/linux/include/linux/dynamic_queue_limits.h \
  /root/edimax-native-build/linux/include/net/net_namespace.h \
    $(wildcard include/config/NF_CONNTRACK) \
    $(wildcard include/config/NF_FLOW_TABLE) \
    $(wildcard include/config/UNIX) \
    $(wildcard include/config/IEEE802154_6LOWPAN) \
    $(wildcard include/config/IP_SCTP) \
    $(wildcard include/config/NETFILTER) \
    $(wildcard include/config/NF_TABLES) \
    $(wildcard include/config/WEXT_CORE) \
    $(wildcard include/config/XFRM) \
    $(wildcard include/config/IP_VS) \
    $(wildcard include/config/MPLS) \
    $(wildcard include/config/CAN) \
    $(wildcard include/config/CRYPTO_USER) \
    $(wildcard include/config/SMC) \
    $(wildcard include/config/DEBUG_NET_SMALL_RTNL) \
    $(wildcard include/config/NET_NS) \
    $(wildcard include/config/NET_NS_REFCNT_TRACKER) \
  /root/edimax-native-build/linux/include/net/flow.h \
  /root/edimax-native-build/linux/include/linux/in6.h \
  /root/edimax-native-build/linux/include/uapi/linux/in6.h \
  /root/edimax-native-build/linux/include/net/inet_dscp.h \
  /root/edimax-native-build/linux/include/net/netns/core.h \
  /root/edimax-native-build/linux/include/net/netns/mib.h \
    $(wildcard include/config/XFRM_STATISTICS) \
    $(wildcard include/config/TLS) \
    $(wildcard include/config/MPTCP) \
  /root/edimax-native-build/linux/include/net/snmp.h \
  /root/edimax-native-build/linux/include/uapi/linux/snmp.h \
  /root/edimax-native-build/linux/include/linux/u64_stats_sync.h \
  /root/edimax-native-build/linux/arch/x86/include/generated/asm/local64.h \
  /root/edimax-native-build/linux/include/asm-generic/local64.h \
  /root/edimax-native-build/linux/include/net/netns/unix.h \
  /root/edimax-native-build/linux/include/net/netns/packet.h \
  /root/edimax-native-build/linux/include/net/netns/ipv4.h \
    $(wildcard include/config/IP_ROUTE_MULTIPATH) \
    $(wildcard include/config/NET_UDP_TUNNEL) \
    $(wildcard include/config/IP_MULTIPLE_TABLES) \
    $(wildcard include/config/IP_ROUTE_CLASSID) \
    $(wildcard include/config/IP_MROUTE) \
    $(wildcard include/config/IP_MROUTE_MULTIPLE_TABLES) \
  /root/edimax-native-build/linux/include/net/inet_frag.h \
  /root/edimax-native-build/linux/include/net/dropreason-core.h \
  /root/edimax-native-build/linux/include/linux/siphash.h \
    $(wildcard include/config/HAVE_EFFICIENT_UNALIGNED_ACCESS) \
  /root/edimax-native-build/linux/include/net/netns/ipv6.h \
    $(wildcard include/config/IPV6_MULTIPLE_TABLES) \
    $(wildcard include/config/IPV6_SUBTREES) \
    $(wildcard include/config/IPV6_MROUTE) \
    $(wildcard include/config/IPV6_MROUTE_MULTIPLE_TABLES) \
    $(wildcard include/config/NF_DEFRAG_IPV6) \
  /root/edimax-native-build/linux/include/net/dst_ops.h \
  /root/edimax-native-build/linux/include/uapi/linux/icmpv6.h \
  /root/edimax-native-build/linux/include/net/netns/nexthop.h \
  /root/edimax-native-build/linux/include/net/netns/ieee802154_6lowpan.h \
  /root/edimax-native-build/linux/include/net/netns/sctp.h \
  /root/edimax-native-build/linux/include/net/netns/netfilter.h \
    $(wildcard include/config/LWTUNNEL) \
    $(wildcard include/config/NETFILTER_FAMILY_ARP) \
    $(wildcard include/config/NETFILTER_FAMILY_BRIDGE) \
    $(wildcard include/config/NF_DEFRAG_IPV4) \
  /root/edimax-native-build/linux/include/linux/netfilter_defs.h \
  /root/edimax-native-build/linux/include/uapi/linux/netfilter.h \
  /root/edimax-native-build/linux/include/linux/in.h \
  /root/edimax-native-build/linux/include/uapi/linux/in.h \
  /root/edimax-native-build/linux/include/net/netns/conntrack.h \
    $(wildcard include/config/NF_CT_PROTO_SCTP) \
    $(wildcard include/config/NF_CT_PROTO_GRE) \
    $(wildcard include/config/NF_CONNTRACK_EVENTS) \
    $(wildcard include/config/NF_CONNTRACK_LABELS) \
  /root/edimax-native-build/linux/include/linux/netfilter/nf_conntrack_tcp.h \
  /root/edimax-native-build/linux/include/uapi/linux/netfilter/nf_conntrack_tcp.h \
  /root/edimax-native-build/linux/include/linux/netfilter/nf_conntrack_sctp.h \
  /root/edimax-native-build/linux/include/uapi/linux/netfilter/nf_conntrack_sctp.h \
  /root/edimax-native-build/linux/include/uapi/linux/netfilter/nf_conntrack_tuple_common.h \
  /root/edimax-native-build/linux/include/linux/netfilter/nf_conntrack_common.h \
  /root/edimax-native-build/linux/include/uapi/linux/netfilter/nf_conntrack_common.h \
  /root/edimax-native-build/linux/include/net/netns/nftables.h \
  /root/edimax-native-build/linux/include/net/netns/xfrm.h \
  /root/edimax-native-build/linux/include/uapi/linux/xfrm.h \
  /root/edimax-native-build/linux/include/net/netns/mpls.h \
  /root/edimax-native-build/linux/include/net/netns/can.h \
  /root/edimax-native-build/linux/include/net/netns/xdp.h \
  /root/edimax-native-build/linux/include/net/netns/smc.h \
  /root/edimax-native-build/linux/include/net/netns/bpf.h \
  /root/edimax-native-build/linux/include/net/netns/mctp.h \
  /root/edimax-native-build/linux/include/linux/hashtable.h \
  /root/edimax-native-build/linux/include/net/net_trackers.h \
  /root/edimax-native-build/linux/include/linux/ref_tracker.h \
    $(wildcard include/config/REF_TRACKER) \
  /root/edimax-native-build/linux/include/linux/stackdepot.h \
    $(wildcard include/config/STACKDEPOT) \
    $(wildcard include/config/STACKDEPOT_MAX_FRAMES) \
    $(wildcard include/config/STACKDEPOT_ALWAYS_INIT) \
  /root/edimax-native-build/linux/include/linux/ns_common.h \
    $(wildcard include/config/IPC_NS) \
    $(wildcard include/config/PID_NS) \
    $(wildcard include/config/TIME_NS) \
    $(wildcard include/config/UTS_NS) \
  /root/edimax-native-build/linux/include/linux/skbuff.h \
    $(wildcard include/config/BRIDGE_NETFILTER) \
    $(wildcard include/config/NET_TC_SKB_EXT) \
    $(wildcard include/config/MAX_SKB_FRAGS) \
    $(wildcard include/config/NET_SOCK_MSG) \
    $(wildcard include/config/SKB_EXTENSIONS) \
    $(wildcard include/config/WIRELESS) \
    $(wildcard include/config/IPV6_NDISC_NODETYPE) \
    $(wildcard include/config/NETFILTER_XT_TARGET_TRACE) \
    $(wildcard include/config/NET_SWITCHDEV) \
    $(wildcard include/config/NET_REDIRECT) \
    $(wildcard include/config/NETFILTER_SKIP_EGRESS) \
    $(wildcard include/config/SKB_DECRYPTED) \
    $(wildcard include/config/NET_RX_BUSY_POLL) \
    $(wildcard include/config/NETWORK_SECMARK) \
    $(wildcard include/config/DEBUG_NET) \
    $(wildcard include/config/FAIL_SKB_REALLOC) \
    $(wildcard include/config/NETWORK_PHY_TIMESTAMPING) \
    $(wildcard include/config/MCTP_FLOWS) \
  /root/edimax-native-build/linux/include/linux/bvec.h \
  /root/edimax-native-build/linux/include/linux/highmem.h \
  /root/edimax-native-build/linux/include/linux/cacheflush.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/cacheflush.h \
  /root/edimax-native-build/linux/include/linux/mm.h \
    $(wildcard include/config/HAVE_ARCH_MMAP_RND_BITS) \
    $(wildcard include/config/HAVE_ARCH_MMAP_RND_COMPAT_BITS) \
    $(wildcard include/config/ARCH_USES_HIGH_VMA_FLAGS) \
    $(wildcard include/config/ARCH_HAS_PKEYS) \
    $(wildcard include/config/ARCH_PKEY_BITS) \
    $(wildcard include/config/ARM64_GCS) \
    $(wildcard include/config/PARISC) \
    $(wildcard include/config/SPARC64) \
    $(wildcard include/config/ARM64_MTE) \
    $(wildcard include/config/HAVE_ARCH_USERFAULTFD_MINOR) \
    $(wildcard include/config/PPC32) \
    $(wildcard include/config/FIND_NORMAL_PAGE) \
    $(wildcard include/config/SHMEM) \
    $(wildcard include/config/HAVE_GIGANTIC_FOLIOS) \
    $(wildcard include/config/ARCH_HAS_PTE_SPECIAL) \
    $(wildcard include/config/ASYNC_KERNEL_PGTABLE_FREE) \
    $(wildcard include/config/SPLIT_PTE_PTLOCKS) \
    $(wildcard include/config/HIGHPTE) \
    $(wildcard include/config/DEBUG_VM_RB) \
    $(wildcard include/config/PAGE_POISONING) \
    $(wildcard include/config/INIT_ON_ALLOC_DEFAULT_ON) \
    $(wildcard include/config/INIT_ON_FREE_DEFAULT_ON) \
    $(wildcard include/config/DEBUG_PAGEALLOC) \
    $(wildcard include/config/ARCH_WANT_OPTIMIZE_DAX_VMEMMAP) \
    $(wildcard include/config/HUGETLBFS) \
    $(wildcard include/config/MAPPING_DIRTY_HELPERS) \
    $(wildcard include/config/MSEAL_SYSTEM_MAPPINGS) \
  /root/edimax-native-build/linux/include/linux/pgalloc_tag.h \
  /root/edimax-native-build/linux/include/linux/page_ext.h \
  /root/edimax-native-build/linux/include/linux/stacktrace.h \
    $(wildcard include/config/ARCH_STACKWALK) \
    $(wildcard include/config/STACKTRACE) \
    $(wildcard include/config/HAVE_RELIABLE_STACKTRACE) \
  /root/edimax-native-build/linux/include/linux/page_ref.h \
    $(wildcard include/config/DEBUG_PAGE_REF) \
  /root/edimax-native-build/linux/include/linux/sizes.h \
  /root/edimax-native-build/linux/include/linux/pgtable.h \
    $(wildcard include/config/ARCH_HAS_NONLEAF_PMD_YOUNG) \
    $(wildcard include/config/ARCH_HAS_HW_PTE_YOUNG) \
    $(wildcard include/config/GUP_GET_PXX_LOW_HIGH) \
    $(wildcard include/config/ARCH_WANT_PMD_MKWRITE) \
    $(wildcard include/config/HAVE_ARCH_HUGE_VMAP) \
    $(wildcard include/config/X86_ESPFIX64) \
  /root/edimax-native-build/linux/include/linux/memremap.h \
    $(wildcard include/config/DEVICE_PRIVATE) \
    $(wildcard include/config/PCI_P2PDMA) \
  /root/edimax-native-build/linux/include/linux/ioport.h \
  /root/edimax-native-build/linux/include/linux/cacheinfo.h \
    $(wildcard include/config/ACPI_PPTT) \
    $(wildcard include/config/ARM) \
    $(wildcard include/config/ARCH_HAS_CPU_CACHE_ALIASING) \
  /root/edimax-native-build/linux/include/linux/cpuhplock.h \
  /root/edimax-native-build/linux/include/linux/huge_mm.h \
    $(wildcard include/config/PGTABLE_HAS_HUGE_LEAVES) \
    $(wildcard include/config/PERSISTENT_HUGE_ZERO_FOLIO) \
  /root/edimax-native-build/linux/include/linux/vmstat.h \
    $(wildcard include/config/VM_EVENT_COUNTERS) \
    $(wildcard include/config/DEBUG_TLBFLUSH) \
    $(wildcard include/config/PER_VMA_LOCK_STATS) \
  /root/edimax-native-build/linux/include/linux/vm_event_item.h \
    $(wildcard include/config/MEMORY_BALLOON) \
    $(wildcard include/config/BALLOON_COMPACTION) \
    $(wildcard include/config/X86) \
  /root/edimax-native-build/linux/include/asm-generic/cacheflush.h \
  /root/edimax-native-build/linux/include/linux/kmsan.h \
  /root/edimax-native-build/linux/include/linux/dma-direction.h \
  /root/edimax-native-build/linux/include/linux/hardirq.h \
  /root/edimax-native-build/linux/include/linux/context_tracking_state.h \
    $(wildcard include/config/CONTEXT_TRACKING_USER) \
    $(wildcard include/config/CONTEXT_TRACKING) \
  /root/edimax-native-build/linux/include/linux/ftrace_irq.h \
    $(wildcard include/config/HWLAT_TRACER) \
    $(wildcard include/config/OSNOISE_TRACER) \
  /root/edimax-native-build/linux/include/linux/vtime.h \
    $(wildcard include/config/VIRT_CPU_ACCOUNTING) \
    $(wildcard include/config/IRQ_TIME_ACCOUNTING) \
  /root/edimax-native-build/linux/arch/x86/include/asm/hardirq.h \
    $(wildcard include/config/KVM_INTEL) \
    $(wildcard include/config/KVM) \
    $(wildcard include/config/X86_THERMAL_VECTOR) \
    $(wildcard include/config/X86_MCE_THRESHOLD) \
    $(wildcard include/config/X86_MCE_AMD) \
    $(wildcard include/config/X86_HV_CALLBACK_VECTOR) \
    $(wildcard include/config/HYPERV) \
    $(wildcard include/config/X86_POSTED_MSI) \
  /root/edimax-native-build/linux/include/linux/highmem-internal.h \
  /root/edimax-native-build/linux/include/net/checksum.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/checksum.h \
    $(wildcard include/config/GENERIC_CSUM) \
  /root/edimax-native-build/linux/arch/x86/include/asm/checksum_64.h \
  /root/edimax-native-build/linux/include/linux/dma-mapping.h \
    $(wildcard include/config/DMA_API_DEBUG) \
    $(wildcard include/config/HAS_DMA) \
    $(wildcard include/config/IOMMU_DMA) \
    $(wildcard include/config/DMA_NEED_SYNC) \
    $(wildcard include/config/NEED_DMA_MAP_STATE) \
  /root/edimax-native-build/linux/include/linux/device.h \
    $(wildcard include/config/GENERIC_MSI_IRQ) \
    $(wildcard include/config/ENERGY_MODEL) \
    $(wildcard include/config/PINCTRL) \
    $(wildcard include/config/ARCH_HAS_DMA_OPS) \
    $(wildcard include/config/DMA_DECLARE_COHERENT) \
    $(wildcard include/config/DMA_CMA) \
    $(wildcard include/config/SWIOTLB) \
    $(wildcard include/config/SWIOTLB_DYNAMIC) \
    $(wildcard include/config/ARCH_HAS_SYNC_DMA_FOR_DEVICE) \
    $(wildcard include/config/ARCH_HAS_SYNC_DMA_FOR_CPU) \
    $(wildcard include/config/ARCH_HAS_SYNC_DMA_FOR_CPU_ALL) \
    $(wildcard include/config/DMA_OPS_BYPASS) \
    $(wildcard include/config/PM) \
    $(wildcard include/config/PM_SLEEP) \
    $(wildcard include/config/OF) \
    $(wildcard include/config/DEVTMPFS) \
  /root/edimax-native-build/linux/include/linux/dev_printk.h \
  /root/edimax-native-build/linux/include/linux/energy_model.h \
  /root/edimax-native-build/linux/include/linux/sched/cpufreq.h \
    $(wildcard include/config/CPU_FREQ) \
  /root/edimax-native-build/linux/include/linux/sched/topology.h \
    $(wildcard include/config/SCHED_CLUSTER) \
    $(wildcard include/config/SCHED_MC) \
    $(wildcard include/config/CPU_FREQ_GOV_SCHEDUTIL) \
  /root/edimax-native-build/linux/include/linux/sched/idle.h \
  /root/edimax-native-build/linux/include/linux/sched/sd_flags.h \
  /root/edimax-native-build/linux/include/linux/klist.h \
  /root/edimax-native-build/linux/include/linux/pm.h \
    $(wildcard include/config/VT_CONSOLE_SLEEP) \
    $(wildcard include/config/CXL_SUSPEND) \
    $(wildcard include/config/PM_CLK) \
    $(wildcard include/config/PM_GENERIC_DOMAINS) \
  /root/edimax-native-build/linux/include/linux/device/bus.h \
    $(wildcard include/config/ACPI) \
  /root/edimax-native-build/linux/include/linux/device/class.h \
  /root/edimax-native-build/linux/include/linux/device/devres.h \
    $(wildcard include/config/HAS_IOMEM) \
  /root/edimax-native-build/linux/include/linux/device/driver.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/device.h \
  /root/edimax-native-build/linux/include/linux/pm_wakeup.h \
  /root/edimax-native-build/linux/include/linux/scatterlist.h \
    $(wildcard include/config/NEED_SG_DMA_LENGTH) \
    $(wildcard include/config/NEED_SG_DMA_FLAGS) \
    $(wildcard include/config/DEBUG_SG) \
    $(wildcard include/config/SGL_ALLOC) \
    $(wildcard include/config/ARCH_NO_SG_CHAIN) \
    $(wildcard include/config/SG_POOL) \
  /root/edimax-native-build/linux/arch/x86/include/asm/io.h \
    $(wildcard include/config/MTRR) \
    $(wildcard include/config/X86_PAT) \
  /root/edimax-native-build/linux/arch/x86/include/generated/asm/early_ioremap.h \
  /root/edimax-native-build/linux/include/asm-generic/early_ioremap.h \
    $(wildcard include/config/GENERIC_EARLY_IOREMAP) \
  /root/edimax-native-build/linux/arch/x86/include/asm/shared/io.h \
  /root/edimax-native-build/linux/include/asm-generic/io.h \
    $(wildcard include/config/GENERIC_IOMAP) \
    $(wildcard include/config/TRACE_MMIO_ACCESS) \
    $(wildcard include/config/HAS_IOPORT) \
    $(wildcard include/config/GENERIC_IOREMAP) \
    $(wildcard include/config/HAS_IOPORT_MAP) \
  /root/edimax-native-build/linux/include/asm-generic/iomap.h \
  /root/edimax-native-build/linux/include/asm-generic/pci_iomap.h \
    $(wildcard include/config/PCI) \
    $(wildcard include/config/NO_GENERIC_PCI_IOPORT_MAP) \
    $(wildcard include/config/GENERIC_PCI_IOMAP) \
  /root/edimax-native-build/linux/include/linux/logic_pio.h \
    $(wildcard include/config/INDIRECT_PIO) \
  /root/edimax-native-build/linux/include/linux/fwnode.h \
  /root/edimax-native-build/linux/include/linux/netdev_features.h \
  /root/edimax-native-build/linux/include/net/flow_dissector.h \
  /root/edimax-native-build/linux/include/uapi/linux/if_ether.h \
  /root/edimax-native-build/linux/include/uapi/linux/pkt_cls.h \
    $(wildcard include/config/NET_CLS_ACT) \
  /root/edimax-native-build/linux/include/uapi/linux/pkt_sched.h \
  /root/edimax-native-build/linux/include/uapi/linux/if_packet.h \
  /root/edimax-native-build/linux/include/linux/page_frag_cache.h \
  /root/edimax-native-build/linux/include/net/net_debug.h \
  /root/edimax-native-build/linux/include/net/netmem.h \
  /root/edimax-native-build/linux/include/linux/seq_file_net.h \
  /root/edimax-native-build/linux/include/net/netprio_cgroup.h \
  /root/edimax-native-build/linux/include/linux/cgroup.h \
    $(wildcard include/config/DEBUG_CGROUP_REF) \
    $(wildcard include/config/CGROUP_CPUACCT) \
    $(wildcard include/config/SOCK_CGROUP_DATA) \
    $(wildcard include/config/CGROUP_DATA) \
    $(wildcard include/config/CGROUP_BPF) \
  /root/edimax-native-build/linux/include/uapi/linux/cgroupstats.h \
  /root/edimax-native-build/linux/include/uapi/linux/taskstats.h \
  /root/edimax-native-build/linux/include/linux/nsproxy.h \
  /root/edimax-native-build/linux/include/linux/user_namespace.h \
    $(wildcard include/config/INOTIFY_USER) \
    $(wildcard include/config/FANOTIFY) \
    $(wildcard include/config/BINFMT_MISC) \
    $(wildcard include/config/PERSISTENT_KEYRINGS) \
  /root/edimax-native-build/linux/include/linux/rculist_nulls.h \
  /root/edimax-native-build/linux/include/linux/kernel_stat.h \
    $(wildcard include/config/GENERIC_IRQ_STAT_SNAPSHOT) \
  /root/edimax-native-build/linux/include/linux/interrupt.h \
    $(wildcard include/config/IRQ_FORCED_THREADING) \
    $(wildcard include/config/GENERIC_IRQ_PROBE) \
    $(wildcard include/config/IRQ_TIMINGS) \
  /root/edimax-native-build/linux/include/linux/irqreturn.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/irq.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/irq_vectors.h \
    $(wildcard include/config/PCI_MSI) \
  /root/edimax-native-build/linux/arch/x86/include/asm/sections.h \
  /root/edimax-native-build/linux/include/asm-generic/sections.h \
    $(wildcard include/config/HAVE_FUNCTION_DESCRIPTORS) \
  /root/edimax-native-build/linux/include/linux/cgroup-defs.h \
    $(wildcard include/config/CGROUP_NET_CLASSID) \
  /root/edimax-native-build/linux/include/linux/bpf-cgroup-defs.h \
    $(wildcard include/config/BPF_LSM) \
  /root/edimax-native-build/linux/include/linux/psi_types.h \
  /root/edimax-native-build/linux/include/linux/kthread.h \
  /root/edimax-native-build/linux/include/linux/cgroup_subsys.h \
    $(wildcard include/config/CGROUP_DEVICE) \
    $(wildcard include/config/CGROUP_FREEZER) \
    $(wildcard include/config/CGROUP_PERF) \
    $(wildcard include/config/CGROUP_HUGETLB) \
    $(wildcard include/config/CGROUP_PIDS) \
    $(wildcard include/config/CGROUP_RDMA) \
    $(wildcard include/config/CGROUP_MISC) \
    $(wildcard include/config/CGROUP_DMEM) \
    $(wildcard include/config/CGROUP_DEBUG) \
  /root/edimax-native-build/linux/include/linux/cgroup_namespace.h \
  /root/edimax-native-build/linux/include/linux/cgroup_refcnt.h \
  /root/edimax-native-build/linux/include/uapi/linux/neighbour.h \
  /root/edimax-native-build/linux/include/linux/netlink.h \
  /root/edimax-native-build/linux/include/net/scm.h \
    $(wildcard include/config/SECURITY_NETWORK) \
  /root/edimax-native-build/linux/include/linux/net.h \
  /root/edimax-native-build/linux/include/linux/once.h \
  /root/edimax-native-build/linux/include/linux/sockptr.h \
  /root/edimax-native-build/linux/include/uapi/linux/net.h \
  /root/edimax-native-build/linux/include/linux/file.h \
  /root/edimax-native-build/linux/include/linux/security.h \
    $(wildcard include/config/SECURITY_INFINIBAND) \
    $(wildcard include/config/SECURITY_NETWORK_XFRM) \
    $(wildcard include/config/SECURITY_PATH) \
    $(wildcard include/config/SECURITYFS) \
  /root/edimax-native-build/linux/include/linux/kernel_read_file.h \
  /root/edimax-native-build/linux/include/linux/bpf.h \
    $(wildcard include/config/DEBUG_KERNEL) \
    $(wildcard include/config/FINEIBT) \
    $(wildcard include/config/BPF_JIT_ALWAYS_ON) \
    $(wildcard include/config/INET) \
  /root/edimax-native-build/linux/include/uapi/linux/bpf.h \
    $(wildcard include/config/BPF_LIRC_MODE2) \
    $(wildcard include/config/EFFICIENT_UNALIGNED_ACCESS) \
    $(wildcard include/config/BPF_KPROBE_OVERRIDE) \
  /root/edimax-native-build/linux/include/uapi/linux/bpf_common.h \
  /root/edimax-native-build/linux/include/uapi/linux/filter.h \
  /root/edimax-native-build/linux/include/crypto/sha2.h \
  /root/edimax-native-build/linux/include/linux/kallsyms.h \
    $(wildcard include/config/KALLSYMS_ALL) \
  /root/edimax-native-build/linux/include/linux/bpfptr.h \
  /root/edimax-native-build/linux/include/linux/btf.h \
  /root/edimax-native-build/linux/include/linux/bsearch.h \
  /root/edimax-native-build/linux/include/linux/btf_ids.h \
  /root/edimax-native-build/linux/include/uapi/linux/btf.h \
  /root/edimax-native-build/linux/include/linux/rcupdate_trace.h \
    $(wildcard include/config/TASKS_TRACE_RCU_READ_MB) \
  /root/edimax-native-build/linux/include/linux/static_call.h \
  /root/edimax-native-build/linux/include/linux/cpu.h \
    $(wildcard include/config/GENERIC_CPU_DEVICES) \
    $(wildcard include/config/PM_SLEEP_SMP) \
    $(wildcard include/config/PM_SLEEP_SMP_NONZERO_CPU) \
    $(wildcard include/config/ARCH_HAS_CPU_FINALIZE_INIT) \
    $(wildcard include/config/CPU_MITIGATIONS) \
  /root/edimax-native-build/linux/include/linux/node.h \
    $(wildcard include/config/HMEM_REPORTING) \
  /root/edimax-native-build/linux/include/linux/cpuhotplug.h \
    $(wildcard include/config/HOTPLUG_CORE_SYNC_DEAD) \
  /root/edimax-native-build/linux/arch/x86/include/asm/static_call.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/text-patching.h \
    $(wildcard include/config/UML_X86) \
  /root/edimax-native-build/linux/include/linux/memcontrol.h \
    $(wildcard include/config/MEMCG_NMI_SAFETY_REQUIRES_ATOMIC) \
  /root/edimax-native-build/linux/include/linux/page_counter.h \
  /root/edimax-native-build/linux/include/linux/vmpressure.h \
  /root/edimax-native-build/linux/include/linux/eventfd.h \
  /root/edimax-native-build/linux/include/uapi/linux/eventfd.h \
  /root/edimax-native-build/linux/include/linux/writeback.h \
  /root/edimax-native-build/linux/include/linux/flex_proportions.h \
  /root/edimax-native-build/linux/include/linux/backing-dev-defs.h \
  /root/edimax-native-build/linux/include/linux/blk_types.h \
    $(wildcard include/config/FAIL_MAKE_REQUEST) \
    $(wildcard include/config/BLK_CGROUP_IOCOST) \
    $(wildcard include/config/BLK_INLINE_ENCRYPTION) \
    $(wildcard include/config/BLK_DEV_INTEGRITY) \
  /root/edimax-native-build/linux/include/linux/pagevec.h \
  /root/edimax-native-build/linux/include/linux/bio.h \
    $(wildcard include/config/BLK_DEV_ZONED) \
  /root/edimax-native-build/linux/include/linux/mempool.h \
  /root/edimax-native-build/linux/include/linux/cfi.h \
  /root/edimax-native-build/linux/arch/x86/include/asm/cfi.h \
    $(wildcard include/config/FINEIBT_BHI) \
    $(wildcard include/config/FUNCTION_PADDING_CFI) \
  /root/edimax-native-build/linux/arch/x86/include/asm/rqspinlock.h \
    $(wildcard include/config/QUEUED_SPINLOCKS) \
  /root/edimax-native-build/linux/include/asm-generic/rqspinlock.h \
  /root/edimax-native-build/linux/include/linux/bpf_types.h \
    $(wildcard include/config/NETFILTER_BPF_LINK) \
  /root/edimax-native-build/linux/include/uapi/linux/lsm.h \
  /root/edimax-native-build/linux/include/linux/lsm/selinux.h \
    $(wildcard include/config/SECURITY_SELINUX) \
  /root/edimax-native-build/linux/include/linux/lsm/smack.h \
    $(wildcard include/config/SECURITY_SMACK) \
  /root/edimax-native-build/linux/include/linux/lsm/apparmor.h \
    $(wildcard include/config/SECURITY_APPARMOR) \
  /root/edimax-native-build/linux/include/linux/lsm/bpf.h \
  /root/edimax-native-build/linux/include/net/compat.h \
  /root/edimax-native-build/linux/include/uapi/linux/netlink.h \
  /root/edimax-native-build/linux/include/uapi/linux/netdevice.h \
  /root/edimax-native-build/linux/include/linux/if_ether.h \
  /root/edimax-native-build/linux/include/linux/if_link.h \
  /root/edimax-native-build/linux/include/uapi/linux/if_link.h \
  /root/edimax-native-build/linux/include/uapi/linux/if_bonding.h \
  /root/edimax-native-build/linux/include/uapi/linux/netdev.h \
  /root/edimax-native-build/linux/include/net/neighbour_tables.h \
  /root/edimax-native-build/linux/include/linux/rtnetlink.h \
    $(wildcard include/config/NET_INGRESS) \
  /root/edimax-native-build/linux/include/uapi/linux/rtnetlink.h \
  /root/edimax-native-build/linux/include/uapi/linux/if_addr.h \
  /root/edimax-native-build/linux/include/linux/usb.h \
    $(wildcard include/config/USB_MON) \
    $(wildcard include/config/USB_XHCI_SIDEBAND) \
    $(wildcard include/config/USB_LED_TRIG) \
  /root/edimax-native-build/linux/include/linux/mod_devicetable.h \
  /root/edimax-native-build/linux/include/uapi/linux/mei.h \
  /root/edimax-native-build/linux/include/uapi/linux/mei_uuid.h \
  /root/edimax-native-build/linux/include/linux/usb/ch9.h \
  /root/edimax-native-build/linux/include/uapi/linux/usb/ch9.h \
  /root/edimax-native-build/linux/include/linux/pm_runtime.h \
  /root/edimax-native-build/linux/include/net/mac80211.h \
    $(wildcard include/config/MAC80211_DEBUGFS) \
    $(wildcard include/config/NL80211_TESTMODE) \
    $(wildcard include/config/MAC80211_LEDS) \
  /root/edimax-native-build/linux/include/linux/ieee80211.h \
  /root/edimax-native-build/linux/include/linux/etherdevice.h \
  /root/edimax-native-build/linux/include/linux/crc32.h \
    $(wildcard include/config/CRC32_ARCH) \
  /root/edimax-native-build/linux/include/linux/bitrev.h \
    $(wildcard include/config/HAVE_ARCH_BITREVERSE) \
  /root/edimax-native-build/linux/include/linux/unaligned.h \
  /root/edimax-native-build/linux/include/linux/unaligned/packed_struct.h \
  /root/edimax-native-build/linux/include/vdso/unaligned.h \
  /root/edimax-native-build/linux/include/linux/ieee80211-ht.h \
  /root/edimax-native-build/linux/include/linux/ieee80211-vht.h \
  /root/edimax-native-build/linux/include/linux/ieee80211-he.h \
  /root/edimax-native-build/linux/include/linux/ieee80211-eht.h \
  /root/edimax-native-build/linux/include/linux/ieee80211-uhr.h \
  /root/edimax-native-build/linux/include/linux/ieee80211-mesh.h \
  /root/edimax-native-build/linux/include/net/cfg80211.h \
    $(wildcard include/config/CFG80211_WEXT) \
    $(wildcard include/config/CFG80211_DEBUGFS) \
  /root/edimax-native-build/linux/include/linux/ethtool.h \
  /root/edimax-native-build/linux/include/uapi/linux/ethtool.h \
  /root/edimax-native-build/linux/include/uapi/linux/ethtool_netlink_generated.h \
  /root/edimax-native-build/linux/include/uapi/linux/net_tstamp.h \
  /root/edimax-native-build/linux/include/uapi/linux/rfkill.h \
  /root/edimax-native-build/linux/include/uapi/linux/nl80211.h \
  /root/edimax-native-build/linux/include/linux/rfkill.h \
    $(wildcard include/config/RFKILL) \
    $(wildcard include/config/RFKILL_LEDS) \
  /root/edimax-native-build/linux/include/linux/leds.h \
    $(wildcard include/config/LEDS_TRIGGERS) \
    $(wildcard include/config/LEDS_BRIGHTNESS_HW_CHANGED) \
    $(wildcard include/config/LEDS_TRIGGER_DISK) \
    $(wildcard include/config/LEDS_TRIGGER_MTD) \
    $(wildcard include/config/LEDS_TRIGGER_CAMERA) \
    $(wildcard include/config/LEDS_TRIGGER_BACKLIGHT) \
    $(wildcard include/config/LEDS_GPIO_REGISTER) \
    $(wildcard include/config/LEDS_TRIGGER_CPU) \
  /root/edimax-native-build/linux/include/dt-bindings/leds/common.h \
  /root/edimax-native-build/linux/include/net/regulatory.h \
  /root/edimax-native-build/linux/include/net/codel.h \
  /root/edimax-native-build/linux/include/net/ieee80211_radiotap.h \

edimax_h2c.o: $(deps_edimax_h2c.o)

$(deps_edimax_h2c.o):

edimax_h2c.o: $(wildcard /root/edimax-native-build/linux/tools/objtool/objtool)
