# Complexity tables (D1–D9)

Notation: n = number of items or elements; l = active loans; w = waiting requests; k = returned results; L/P = name/prefix length; c = maximum children searched per node; r = IDs at a terminal; V = visited trie nodes. Fixed-length keys are assumed for conventional hash bounds. These are **structure-level** bounds, not whole application transaction timings.

| Module | Operations and time | Auxiliary/total space | Actual application use / trade-off |
|---|---|---|---|
| D1 Hash table | insert expected amortized O(1); get, contains, delete expected O(1); worst O(n) with collisions; resize O(n) expected | O(n) total | Exact ID and serial lookup, queue lookup; chaining handles collisions; unordered. |
| D2 AVL | insert, delete O(log n); single/double rotation O(1); traversal O(n); range O(log n+k) | O(n) total, O(log n) recursion | A–Z and category index; range queries on category; two indexes cost memory. |
| D3 Trie | insert/remove O(Lc+r); search O(Pc+V+k) | O(total characters+IDs) | Name prefix results; shared prefixes save repeated text; child lists avoid dictionary shortcut but branching adds a factor. |
| D4 Queue | enqueue, dequeue, front, is_empty O(1) | O(w) total | Per-item FIFO waitlists; no efficient arbitrary search. |
| D5 Stack | push amortized O(1); pop, peek O(1) | O(1) app (one eligible undo) | Last return snapshot; only one level, must invalidate if later transaction affects item. |
| D6 Min-heap | heapify O(l); insert/extract_min O(log l); peek O(1) | O(l) total | Earliest due date first; extract only overdue records. |
| D7 Linked list | insert O(1); remove/traverse O(l) | O(l) total | Active loan record store; no random access. |
| D8 Merge sort | best/average/worst O(n log n); stable | O(n) auxiliary | Sort exported history and inventory; stable ordering; requires additional arrays. |
| D9 Binary search | best O(1), worst O(log n) | O(1) auxiliary | Validate category within sorted category index; requires ordered input. |

## End-to-end costs
- Initial index rebuild and every committed inventory/loan mutation: O(n log n + l + w) with bounded names, plus database I/O; implemented as a deliberate consistency-first strategy for this prototype. SQLite write cost also depends on indexes and disk.
- Exact lookup: expected O(1); category validation O(log C), where C is category count. Prefix query returns k results and sorts them via merge sort, so include O(k log k). Browse traversal O(n) or category range O(log n+k). The UI renders only 50 rows per page, not all matches.
- Overdue dashboard: O(l + o log l), where o is overdue results, assuming expected constant hash lookup. Active loan permission filtering O(l).
- Export: O(n log n) inventory, O(h log h) history; h is loan history count. Backup/restore depend on bytes read/written plus index rebuild after restore.
- Full list output cannot be O(1) or O(log n) if k results must be materialized; the target applies to exact lookups, not arbitrary output size.
