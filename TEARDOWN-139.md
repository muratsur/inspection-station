# Intermittent exit 139 at editor shutdown (faulting module identified)

**Status:** captured, and the teardown-order question is answered (below). The fault is an ACCESS_VIOLATION inside `ntdll.dll` (offset `0x9566`), reached from the
CRT exit path through `SlateCore` static destructors — i.e. after the editor has already logged
`Log file closed`. It does not affect playtest results, screenshots or saved data.

## Symptom

`UnrealEditor-Cmd.exe` running the tread playtest (`Scripts/TestTreadGauge.py`, `-windowed -unattended -nosound`)
sometimes ends with **exit code 139** (`0xC0000005`) instead of 0.

- Every case (`TREAD_CASE_PASS`) and the verdict line (`TREAD_PIE_PASS`) complete first.
- The engine log is complete and identical to a clean run: `LogExit: Editor shut down` →
  `Object subsystem successfully closed` → `~FD3D12DynamicRHI` → `LogExit: Exiting.` → `Log file closed`.
- Frequency: roughly 10–12% per run (5/40 in one evening; later loops saw 1/8, 1/3 and 1/1).

## The capture

Out-of-process catchers cannot see this fault: it is raised after `ExitProcess` has begun, so WER never
reports it and `WerFault`/`AeDebug` are never invoked (verified with a control crash: with `WerSvc` running,
`AeDebug` → ProcDump dumped a deliberate null-pointer write and logged Application Error 1000; the editor's
139 minutes later produced neither). A debugger attached before the fault suppresses it (8/8 clean).

It took an **in-process** catcher: a temporary UE plugin (`Plugins/DiagDump`, removed after the runs) with a
pinned module, a vectored exception handler on `0xC0000005`, a Toolhelp module snapshot refreshed every
120 ms, a stack scan taken from the exception context, and `MiniDumpWriteDump`.

Its source is archived at **`Saved/DiagDump/`** — descriptor, `DiagDump.Build.cs`, `DiagDump.cpp`, the
throwaway host project, and `README.md` with the exact UBT command. It is not in git: the plugin was never
committed, so `Saved/DiagDump/` is the only copy, and the archive was rebuilt from it to confirm it still
compiles (61,952-byte `UnrealEditor-DiagDump.dll`).

Two crashes in different loop runs hit exactly the same address:

| run | exit | playtest | address | faulting module |
| --- | --- | --- | --- | --- |
| first armed run (PID 21312) | 139 | `TREAD_PIE_PASS` | `0x7FF8727B9566` | **`ntdll.dll+0x9566`** |
| `Diag3` (PID 3996) | 139 | `TREAD_PIE_PASS` | `0x7FF8727B9566` | **`ntdll.dll+0x9566`** |

Kept evidence for the second run: `Saved/Logs/VehDump/av-1-3996.txt` and `av-1-3996.dmp`, engine log
`Saved/Logs/Diag3.log`. (The first run's files were deleted when the capture directory was reset before the
second loop; its report was read before that and showed the same address.)

## Stack at the fault (unwound from the retained dump)

The plugin's report is a raw stack scan, which is noisy above the first few frames — it also picked up a
stale `ucrtbase` return address that is easy to misread. The retained dump (`av-1-3996.dmp`) contains the
stack bytes, so it can be unwound properly: parse each module's `.pdata`/`UNWIND_INFO` out of the DLLs on
disk and walk frames over the captured memory (`Saved/DiagDump/analysis/Unwind.py`). Every address below was
checked to be a genuine return address (the bytes immediately before it decode as a `call`):

```
 0  ntdll      +0x9566      faulting instruction (inside the heap code)
 1  ntdll      +0x53E2F
 2  ntdll      +0x27850     heap free path (RtlFreeHeap area)
 3  ucrtbase   +0x12D60     free(): mov rcx,[ucrt heap]; call [__imp_RtlFreeHeap]
 4  Core       +0xBFB040    the Core frame that issues that CRT free
 5  Core       +0x3A7A70
 6+ Slate / SlateCore       container teardown: FMemory::Free paths, FTextBlockStyle destructor,
                             delegate access-detector scopes; the same small frames recurse
 ...
43  ucrtbase   +0x49BE0     exit-pass region (three ucrtbase frames 0x498xx/0x49Cxx here)
46  Core       +0xD703D4     process-exit plumbing
```

The important correction: `ucrtbase+0x12D7B` is **`free()`**, not the CRT exit pass. Disassembling the
function at `ucrtbase+0x12D60` shows it loading the ucrt heap handle and calling `RtlFreeHeap` — so the
fault is a plain CRT `free()` of a block whose heap links are unreadable, issued from Slate teardown code
while the exit pass is running further up the stack.

What the teardown frames are: all **unexported, small (0x29–0xE4 byte) functions** — inline container and
template teardown rather than named classes. Where they do call out, they reference `FMemory::Free`, the
low-level memory tracker hooks, an `FTextBlockStyle` destructor, and the multicast-delegate access detector.

Read that as a *shape*, not an identification. It is consistent with a Slate style container (the kind that
holds text styles) being torn down, and it is consistent with ntdll faulting while unlinking a block that is
no longer valid — but neither the container, nor the reason the block is invalid (double free, free after the
heap was released, or plain heap corruption), is proven by what we can see without symbols. Earlier wording
here called it "a double free in a style set's widget-style map"; that is the most likely reading, not an
established fact.

No project, Cesium, RenderDoc or Houdini module appears anywhere in the chain.

### Which static destructor, exactly

Not nameable from this install, and the reason is worth recording: the editor DLLs ship **without PDBs**
(`Engine/Binaries/Win64` has only `UnrealGame.pdb`), so every frame can only be bracketed against the export
table, where these frames fall between exports (nearest-export guesses like `??1FTextBlockStyle+0x1BBF38`
are meaningless — that is 30 MB away in a data section). What *is* established is the level: the destructor
is registered by the Slate/SlateCore module and destroys Slate style containers by calling down into
`FMemory::Free`, i.e. it is module-level CRT exit order, not engine-shutdown code and not a plugin.

## Attempts that could not capture it (kept for context)

| Attempt | Result |
| --- | --- |
| WER `LocalDumps` for `UnrealEditor-Cmd.exe` | No dump, no event — WER is only invoked while the process is still reportable |
| WER `LocalDumps` + `AeDebug` → ProcDump, handler verified with a control crash | Control dumped; the editor's 139 still produced no dump and no event |
| ProcDump attached after the playtest finished (8 runs) | 8/8 exited 0 — an attached debugger suppresses the race |
| ctypes debugger in `Saved/CatchCrash.py` (removed) | Stalled the editor; harness waits timed out |
| Plugin A/B: `CesiumForUnreal` off / `RenderDocPlugin` off | 2/8 and 1/8 still crashed — neither plugin is the cause |

## Teardown-order experiment

Question: does changing the *order* of teardown remove the 139?

The crash sits in the CRT's static-destructor pass (the exit pass at `ucrtbase+0x49BE0`, frames 43-47 of the
chain). Everything the engine does — widget shutdown, `FSlateApplication::Shutdown()`, RHI teardown — has
already run by the time the process reaches that pass, so an ordering change inside engine shutdown cannot
affect it. The one ordering lever left is the pass itself, and the plugin can take it: registered with the
CRT from `ShutdownModule` (after the log has closed, before the module-level destructors), a probe writes
`exitorder-ran.txt` and calls `TerminateProcess(0)`, so the static destructors never run.

Method: `Saved/DiagDump/run-exitorder-loop.sh` plays the same tread playtest (`-windowed -unattended
-nosound -DiagExitOrder`) and records the editor's exit code, the `TREAD_PIE_PASS` line and whether the probe
evaluated. `Saved/DiagDump/run-baseline-loop.sh` is the control: identical, plugin loaded, probe not installed.

| Arm | Runs | Crashes (139) | Verdicts passing |
| --- | --- | --- | --- |
| Probe active (static-destructor pass skipped) | 12 | 0 | 12/12 |
| Control (plugin loaded, destructor pass intact) | 6 | 0 | 6/6 |
| Historical, no plugin | 40 | 5 (~12%) | 40/40 |

Every probe run exited 0 and wrote `exitorder-ran.txt`, so the probe really did run and the pass really was
skipped on all twelve.

**The counts do not prove anything on their own, and should not be quoted as if they did.** At ~12% per run,
twelve clean runs happen ~22% of the time even with the fault alive, and a six-run control is expected to
crash only ~54% of the time — it did not crash either. Both arms are underpowered; the control's 0/6 cannot
be told apart from the probe arm's 0/12. Reproducing at this rate would need tens of runs per arm.

What does carry the conclusion is where the fault is, not how often it happened:

- The 139 is raised **inside** the CRT static-destructor pass, from a destructor Slate/SlateCore registered
  when its module loaded. Everything the engine does at shutdown — widget and style teardown,
  `FSlateApplication::Shutdown()`, RHI release, `LogExit: Exiting.`, `Log file closed` — has already
  completed before that pass starts. So **no teardown-order change inside engine shutdown can affect it**;
  there is nothing left to reorder.
- The only ordering lever is the pass itself, and skipping it removes the opportunity by construction. That
  is what the probe does, and 12/12 clean is consistent with it — consistent, not proven.

That is a **diagnosis, not a fix**: `TerminateProcess` at that point also skips every legitimate destructor
(and the log tail after it), so it is only acceptable as evidence. The project-side answer stays the same as
the verdict below — judge a run by `TREAD_PIE_PASS`.

## Verdict

Known teardown noise: the editor process dies inside Windows' heap code while Slate's static destructors run
after a clean engine shutdown. Nothing the playtest produced is affected. Judge runs by `TREAD_PIE_PASS` in
the log, not by the editor's exit code.

## If it ever needs fixing

- It is a Slate/CRT exit-order problem, not a plugin or gameplay one. A fix would keep the affected Slate
  objects (or the Slate application) alive until after the CRT's atexit teardown, or avoid freeing them from
  a static destructor. The crash is 100% reproducible only by chance (~12%/run), but when it happens it is
  always `ntdll+0x9566` with the stack above.
- To re-capture: rebuild the plugin from `Saved/DiagDump/DiagDump/` (`README.md` there has the UBT command
  line and the host-project workaround for the binary-only `HoudiniEngine`), copy it to `Plugins/DiagDump`,
  add it to the `.uproject` (a byte-identical backup of that file is `Saved/DiagDump/uproject.original`), and
  run the playtest loop. It is diagnostic only — a pinned module with a VEH; it must not be shipped.
