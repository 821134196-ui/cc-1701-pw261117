# GDB Python observer for diagnostic-03.elf
# Dynamic observation only. Breakpoints:
#   mark entry (0x401850)  - record call arguments + pre-event arrays
#   checkpoint (0x401840)  - mark() tail-calls this plain "ret" after each event
#   _IO_printf  (0x405960) - capture the single final= line's argument
# Every emitted line carries a stable OBS id so report claims can trace back.
import gdb

VALUES = 0x4A5B60          # int values[9]
STATE = 0x4A5B20           # struct state (15 ints / 60 bytes; mark writes first 9)
MARK_PC = 0x401850
CHECK_PC = 0x401840
PRINTF_PC = 0x405960
EVENT_NAME = {1: "propose#1", 2: "commit#1", 3: "revert#1", 4: "propose#2"}
MODE_NAME = {0: "propose", 1: "commit", 2: "revert"}
_seq = {"n": 0}


def read_int(addr):
    return int(gdb.parse_and_eval("*(int*)0x%x" % addr))


def read_array(addr, n=9):
    return [read_int(addr + 4 * i) for i in range(n)]


def u32(v):
    v &= 0xFFFFFFFF
    return v - (1 << 32) if v >= (1 << 31) else v


def tag():
    _seq["n"] += 1
    return "OBS-%02d" % _seq["n"]


class MarkBreak(gdb.Breakpoint):
    def stop(self):
        f = gdb.selected_frame()
        r = {n: int(f.read_register(n)) & 0xFFFFFFFFFFFFFFFF
             for n in ("rdi", "rsi", "rdx", "rcx")}
        print("%s MARK-ENTRY  event=%d(%s) mode=%d(%s) edx=%d rcx=0x%x *rcx=%d"
              % (tag(), r["rdi"], EVENT_NAME.get(r["rdi"], "?"), r["rsi"],
                 MODE_NAME.get(r["rsi"], "?"), u32(r["rdx"]),
                 r["rcx"], read_int(r["rcx"])))
        print("%s   pre  values=%s state=%s"
              % (tag(), read_array(VALUES), read_array(STATE)))
        return False


class CheckpointBreak(gdb.Breakpoint):
    def stop(self):
        st = read_array(STATE)
        vals = read_array(VALUES)
        print("%s CHECKPOINT event=%d(%s) mode=%d(%s) state=%s"
              % (tag(), st[1], EVENT_NAME.get(st[1], "?"), st[2],
                 MODE_NAME.get(st[2], "?"), st))
        print("%s   post values=%s effective_head=%d"
              % (tag(), vals, vals[0]))
        return False


class PrintfBreak(gdb.Breakpoint):
    def stop(self):
        f = gdb.selected_frame()
        esi = u32(int(f.read_register("rsi")) & 0xFFFFFFFF)
        print("%s PRINTF final_arg=%d values=%s"
              % (tag(), esi, read_array(VALUES)))
        return False


MarkBreak("*0x%x" % MARK_PC)
CheckpointBreak("*0x%x" % CHECK_PC)
PrintfBreak("*0x%x" % PRINTF_PC)
gdb.execute("run")
