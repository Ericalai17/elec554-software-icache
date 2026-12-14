### Actionable Implementation Plan: Replicating Software-Based Instruction Caching for Embedded Processors

#### 1\. Executive Summary & Research Objectives

Embedded processors designed for real-time and energy-constrained environments frequently omit hardware instruction caches in favor of directly addressed on-chip SRAM or scratchpad memories. While software-managed SRAM eliminates the silicon area, static power, and timing unpredictability associated with hardware tag arrays and miss state machines, it places a heavy burden on software developers to manually partition and manage program code.  
As demonstrated in the foundational research by Miller and Agarwal presented at ASPLOS 2006, a software instruction cache system—combining an offline binary preprocessor with a lightweight resident runtime library—can automatically manage an on-chip SRAM instruction memory. By employing dynamic branch chaining, optimized block allocation, and pre-screening for indirect jumps, such a system can achieve execution performance within 10% of a traditional hardware instruction cache while consuming up to 3% less total processor energy on multimedia workloads.  
This document establishes an actionable, low-overhead implementation plan to replicate, evaluate, and extend the software instruction caching mechanisms detailed by Miller and Agarwal. By replacing complex multimedia benchmark suites with a streamlined micro-benchmark suite and leveraging the open-source  **icacheMips**  infrastructure, this plan reduces total project effort to an estimated  **35 to 55 man-hours** , executable on modern host workstations such as an Apple MacBook Pro M5 or AMD Desktop PC.

#### 2\. Experimental Parameters & Evaluation Matrix

To rigorously evaluate the software instruction cache, the experimental setup must support parameter sweeps across six key architectural and policy dimensions. Each dimension isolates a specific trade-off between runtime management overhead, cache miss rates, and memory utilization.  
The table below outlines the primary configuration parameters to be implemented and evaluated during the experiment.  
Parameter Dimension,Tested Configurations,Primary Trade-Off & Evaluation Target  
Branch Chaining Scope,Off vs. Hits-Only vs. Hits & Misses vs. Full (Calls & Returns),Measures cycle savings from skipping the \~40-cycle runtime lookup versus the memory overhead of maintaining modified target jumps.  
Cache Replacement Policy,"FIFO (First-In, First-Out) vs. Flush (Full Clearing)",Evaluates the 24-cycle unchaining tracking penalty under FIFO against the performance impact of evicting active code under Flush.  
Cache Block Granularity,8-Word vs. 16-Word Blocks,Compares NOP padding waste (\~60–65% in 16-word blocks vs. \~40% in 8-word blocks) against the basic-block splitting overhead of smaller blocks.  
Autoloading Factor,"Single Block vs. Multi-Block (2, 3, or 4 blocks / 16–32 words)",Tests sequential prefetching benefits for long basic blocks against potential capacity pollution in tight SRAM arrays.  
Indirect Jump Pre-Screening,1 vs. 3 vs. 5 Comparison Slots,Balances the latency of inline address comparison sequences against the steep penalty of falling back to the runtime manager on function returns.  
Code Pinning,Dynamic Caching Only vs. Hybrid Static/Dynamic Pinning,Measures execution time variance (jitter) and worst-case execution time (WCET) for critical inner loops locked directly into SRAM.

##### Detailed Parameter Analysis

###### *Branch Chaining Dynamics*

When chaining is disabled, every control-flow change invokes the resident runtime manager, consuming approximately 40 processor cycles per hit. Chaining rewrites the jump instruction in SRAM so subsequent executions transfer control directly to the target block in 0 extra cycles. Evaluating hits-only versus hit-and-miss chaining determines whether preemptive patching introduces unneeded chains that are evicted before reuse.

###### *FIFO vs. Flush Eviction Mechanics*

Under a FIFO policy, evicting an individual cache block requires unchaining all external jumps that point into it. To keep data structures compact, the system statically allocates space for one recorded chain per block. However, as noted by Miller and Agarwal, chains from older blocks to newer blocks are guaranteed not to require unchaining under FIFO because the older block will be evicted first. In contrast, the Flush policy wipes the entire cache upon full capacity, requiring zero unchaining bookkeeping and allowing unrestricted chaining across all block transitions.

###### *Block Size and Padding Optimization*

Fixed-size cache blocks simplify array indexing and hash table management but introduce NOP padding when basic blocks do not align with block boundaries. While 16-word blocks reduce block-splitting jumps, they can result in 60% to 65% padding waste. 8-word blocks reduce padding waste to \~40% but increase basic-block splits. Implementing the  **autoload**  feature allows the preprocessor to tag sequential basic-block segments to fetch up to 32 words in a single runtime request.

###### *Indirect Jump Pre-Screening Depth*

Because indirect jumps (such as function returns JR RA) obtain target addresses dynamically from registers, they cannot be hardcoded to a single physical SRAM address. The system replaces indirect jumps with an inline sequence of target address comparisons. Evaluating 1, 3, and 5 comparison slots identifies the optimal threshold before address comparisons consume more cycles and space than calling into the runtime system.

#### 3\. Infrastructure & Simulation Architecture

To execute the experiment efficiently without building custom compiler infrastructure or hardware from scratch, the project leverages the open-source  **icacheMips**  environment.

##### Tooling Strategy & Rationale

* **Host Workstation Environment:**  Experiments will run natively on macOS (Apple MacBook Pro M5) or Linux/Windows (AMD Desktop PC). The host compiles the MIPS cross-compiler toolchain, binary rewriter scripts, and the cycle-accurate simulator.  
* **Target ISA (MIPS32):**  Miller and Agarwal evaluated their software cache on the MIT Raw processor, which consists of 32-bit RISC tiles based on the MIPS instruction set. icacheMips natively targets MIPS32, eliminating the need to adapt register conventions or instruction encoding formats.  
* **Simulator Cycle & Penalty Calibration:**  The icacheMips execution loop will be instrumented to model the precise memory hierarchy:  
* **On-Chip SRAM Access:**  1 processor cycle per instruction fetch.  
* **Runtime Manager Call:**  \~40 cycles overhead for hash table lookup and block dispatch.  
* **External DRAM Miss Penalty:**  15 to 20 cycles latency penalty per block fetch from external DRAM.

\+-----------------------------------------------------------------------------------+  
\|                                 HOST WORKSTATION                                  \|  
\|                 (Apple MacBook Pro M5 / AMD Ryzen Desktop PC)                     \|  
\+-----------------------------------------------------------------------------------+  
                                          \|  
                                          v  
\+-----------------------------------------------------------------------------------+  
\|                         MIPS32 CROSS-COMPILER & REWRITER                          \|  
\|  \- Compiles C micro-benchmarks into MIPS ELF binaries                              \|  
\|  \- Splits basic blocks into 8/16-word cache blocks                                \|  
\|  \- Emits external DRAM Destinations Table                                          \|  
\+-----------------------------------------------------------------------------------+  
                                          \|  
                                          v  
\+-----------------------------------------------------------------------------------+  
\|                             ICACHEMIPS SIMULATOR CORE                             \|  
\|  \+-----------------------------------------------------------------------------+  \|  
\|  \|                             ON-CHIP SRAM (32 KB)                            \|  \|  
\|  \|  \+---------------------------+  \+----------------------------------------+  \|  \|  
\|  \|  \| Resident Runtime Manager  \|  \| Pinned Functions / SRAM Cache Blocks   \|  \|  \|  
\|  \|  \| (Hash Table & Chaining)   \|  \| (Direct execution / 0-cycle chaining)  \|  \|  \|  
\|  \|  \+---------------------------+  \+----------------------------------------+  \|  \|  
\|  \+-----------------------------------------------------------------------------+  \|  
\|                                         \|                                         \|  
\|                                         v (Miss Penalty: 15-20 cycles)            \|  
\|  \+-----------------------------------------------------------------------------+  \|  
\|  \|                              EXTERNAL DRAM MODEL                            \|  \|  
\|  \|  \- Full Program Code & Destinations Table                                   \|  \|  
\|  \+-----------------------------------------------------------------------------+  \|  
\+-----------------------------------------------------------------------------------+

#### 4\. Micro-Benchmark Suite Design

To eliminate the friction of building full libc system-call traps and porting complex file I/O libraries (such as those in MediaBench), the replication plan utilizes four self-contained, bare-metal C micro-benchmarks. Each kernel is under 50 lines of code, contains zero external library dependencies, and targets a distinct control-flow pattern.

##### Benchmark Specification & Control-Flow Focus

* **Matrix Multiplication (**  **matmul\_kernel**  **)**  
* **Control-Flow Pattern:**  High spatial locality, nested sequential loops, straight-line execution.  
* **Primary Evaluation Target:**  Measures basic block splitting overhead, NOP padding efficiency, and static loop-body chaining performance.  
* **Quicksort Array Partition (**  **qsort\_kernel**  **)**  
* **Control-Flow Pattern:**  Irregular conditional branching, data-dependent execution paths.  
* **Primary Evaluation Target:**  Evaluates conditional branch chaining efficiency and miss rates under unpredictable jump targets.  
* **Recursive Fibonacci (**  **fib\_kernel**  **)**  
* **Control-Flow Pattern:**  Deep call-stack generation, frequent function calls (JAL) and returns (JR RA).  
* **Primary Evaluation Target:**  Measures performance of explicit link-register saving, function call chaining, and indirect jump pre-screening.  
* **FSM State Machine Dispatch (**  **fsm\_kernel**  **)**  
* **Control-Flow Pattern:**  Dense switch-case statements translating into indirect jump tables.  
* **Primary Evaluation Target:**  Evaluates indirect jump address comparison depth (1, 3, and 5 pre-screening slots) and runtime manager fallback frequency.

#### 5\. Technical Implementation Specification

##### Preprocessor & Binary Rewriter Logic

The preprocessor transforms standard MIPS binaries into cache-enabled binaries through three main steps:

1. **Block Partitioning & Padding:**  Splits basic blocks into fixed 8-word or 16-word blocks. Basic blocks shorter than the block size are padded with NOP instructions. Basic blocks longer than the block size are split into multiple blocks joined by explicit jumps.  
2. **Destinations Table Emission:**  Generates a lookup table stored in external DRAM containing the 32-bit virtual target address for every block exit.  
3. **Control-Flow Instruction Modification:**  Replaces original jump and branch targets with absolute calls to specific runtime manager entry points (runtime\_entry\_e1, runtime\_entry\_e2). Function calls (JAL) are converted into an explicit virtual link address save followed by a simple jump.

##### Runtime Manager & Chaining Algorithm

The resident runtime library resides in the lower portion of the SRAM memory space. When a control-flow exit transfers control to runtime\_entry(exit\_slot):  
// Prototype C Logic for In-SRAM Instruction Back-Patching  
void chain\_branch(uint32\_t \*source\_sram\_instr\_ptr, uint32\_t target\_sram\_addr) {  
    // 1\. Calculate MIPS 'J' opcode (Opcode 0x02) with 26-bit target word address  
    uint32\_t jump\_opcode \= 0x08000000;  
    uint32\_t target\_field \= (target\_sram\_addr \>\> 2\) & 0x03FFFFFF;  
      
    // 2\. Encode patched direct jump instruction  
    uint32\_t patched\_instruction \= jump\_opcode \| target\_field;  
      
    // 3\. Overwrite source instruction in SRAM  
    \*source\_sram\_instr\_ptr \= patched\_instruction;  
      
    // 4\. Synchronize instruction pipeline  
    flush\_instruction\_pipeline();  
}

##### Indirect Jump Pre-Screening Sequence

For indirect jumps (JR RA), the rewriter and runtime construct a multi-slot comparison block inside the SRAM:  
\# Inline Pre-Screening Sequence for Indirect Function Return  
LI   \$t0, VIRTUAL\_TARGET\_ADDR\_1      \# Slot 1 Target Virtual Address  
BEQ  \$ra, \$t0, PHYS\_SRAM\_ADDR\_1      \# Chained direct jump to physical SRAM block 1  
LI   \$t0, VIRTUAL\_TARGET\_ADDR\_2      \# Slot 2 Target Virtual Address  
BEQ  \$ra, \$t0, PHYS\_SRAM\_ADDR\_2      \# Chained direct jump to physical SRAM block 2  
J    runtime\_indirect\_fallback       \# Fallback to runtime manager lookup

#### 6\. Phased Execution Roadmap & Effort Allocation

The implementation plan is structured into four sequential phases totaling  **35 to 55 man-hours** .  
\+-----------------------------------------------------------------------------------+  
\| PHASE 1: ENVIRONMENT SETUP & BASELINE (5 \- 8 Hours)                               \|  
\| \- Install MIPS cross-compiler & build icacheMips simulator                        \|  
\| \- Validate execution of un-cached micro-benchmark binaries                        \|  
\+-----------------------------------------------------------------------------------+  
                                          \|  
                                          v  
\+-----------------------------------------------------------------------------------+  
\| PHASE 2: SIMULATOR TIMING & NAIVE CACHE (10 \- 15 Hours)                           \|  
\| \- Instrument icacheMips loop with 1-cycle SRAM and 15-cycle DRAM miss penalties   \|  
\| \- Implement basic block splitter and runtime hash lookup (No Chaining Baseline)   \|  
\+-----------------------------------------------------------------------------------+  
                                          \|  
                                          v  
\+-----------------------------------------------------------------------------------+  
\| PHASE 3: CHAINING & EVICTION ENGINE (12 \- 20 Hours)                               \|  
\| \- Implement SRAM back-patching for direct jumps and function calls                \|  
\| \- Build Flush and FIFO replacement policies with unchaining tracking              \|  
\| \- Implement indirect jump pre-screening slots (1, 3, 5 comparisons)              \|  
\+-----------------------------------------------------------------------------------+  
                                          \|  
                                          v  
\+-----------------------------------------------------------------------------------+  
\| PHASE 4: EXPERIMENTAL SWEEPS & ANALYSIS (8 \- 12 Hours)                            \|  
\| \- Execute automated parameter sweeps across micro-benchmark suite                 \|  
\| \- Collect cycle counts, miss rates, and padding statistics; generate plots        \|  
\+-----------------------------------------------------------------------------------+

##### Detailed Phase Breakdown

###### *Phase 1: Environment Setup & Baseline Validation (5 – 8 Hours)*

* Install mips-linux-gnu-gcc cross-compiler on host machine.  
* Clone and build icacheMips host simulator.  
* Write the 4 micro-benchmark C files and verify native execution in simulator.

###### *Phase 2: Simulator Timing Instrumentation & Naive Cache (10 – 15 Hours)*

* Instrument icacheMips to track exact execution cycles and DRAM fetch latencies.  
* Implement preprocessor basic block splitter (8-word and 16-word fixed blocks).  
* Implement initial runtime manager hash table lookup without chaining.  
* *Deliverable:*  Baseline cycle metrics showing \~3.5×–8.5× slowdown due to unchained runtime calls.

###### *Phase 3: Chaining Engine & Replacement Policies (12 – 20 Hours)*

* Implement in-memory back-patching routines for direct branches, jumps, and JAL calls.  
* Implement  **Flush**  replacement policy (full SRAM clearing).  
* Implement  **FIFO**  replacement policy with 1-slot unchaining tracking.  
* Construct dynamic indirect jump pre-screening sequences.  
* *Deliverable:*  Working software cache recovering 80%–90% of hardware cache performance.

###### *Phase 4: Parameter Sweeps & Performance Synthesis (8 – 12 Hours)*

* Develop Python automation script to execute full parameter grid across micro-benchmarks.  
* Generate comparative performance plots (Execution Cycles vs. Hardware Baseline, Padding Waste %, Chaining Speedup).  
* Synthesize final experimental findings and recommendations for real-time embedded deployment.

