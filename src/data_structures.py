"""
=============================================================================
Module: data_structures.py
Owner: Team Member 1 (Custom & Built-in Data Structures)
Purpose:
    Explicitly implements and documents the four core data structures
    required by the project rubric:
      1. Hash Map (dict)           -> O(1) entity lookup by ID
      2. Queue (collections.deque) -> O(1) FIFO HR screening pipeline
      3. Priority Queue (heapq)    -> O(log n) max-score candidate ranking
      4. Stack (Python list)       -> O(1) LIFO Undo history for edits/status
=============================================================================
"""

from __future__ import annotations

import heapq
from collections import deque
from dataclasses import dataclass
from typing import Any, Generic, Optional, TypeVar

T = TypeVar("T")


class HashRegistry(Generic[T]):
    """
    1. HASH MAP / DICTIONARY WRAPPER
    -------------------------------------------------------------------------
    Maps unique string IDs (e.g., applicant_id, job_id) to domain objects.
    Time Complexity:
        - put / get / remove / contains: O(1) average case, O(n) worst case
        - values / items iteration:      O(n)
    Space Complexity: O(n) where n is the number of stored entities.
    """

    def __init__(self, name: str = "Registry") -> None:
        self.name = name
        # Internal Python dict backed by an open-addressed hash table
        self._store: dict[str, T] = {}

    def put(self, key: str, value: T) -> None:
        """Insert or overwrite an entity in O(1) average time."""
        self._store[key] = value

    def get(self, key: str) -> Optional[T]:
        """Retrieve an entity by ID in O(1) average time."""
        return self._store.get(key)

    def remove(self, key: str) -> Optional[T]:
        """Remove and return an entity by ID in O(1) average time."""
        return self._store.pop(key, None)

    def contains(self, key: str) -> bool:
        """Check key membership in O(1) average time."""
        return key in self._store

    def all(self) -> list[T]:
        """Return all stored entities in insertion order: O(n)."""
        return list(self._store.values())

    def keys(self) -> list[str]:
        return list(self._store.keys())

    def __len__(self) -> int:
        return len(self._store)


class ScreeningQueue:
    """
    2. FIFO QUEUE (collections.deque)
    -------------------------------------------------------------------------
    Manages incoming job applications in First-In, First-Out (FIFO) order
    so HR screens candidates fairly in submission order.
    Time Complexity:
        - enqueue (append):   O(1)
        - dequeue (popleft):  O(1)  [vs O(n) if using list.pop(0)]
        - peek:               O(1)
    Space Complexity: O(n) for n queued application IDs.
    """

    def __init__(self) -> None:
        # Doubly-linked block deque avoids O(n) array shifting on popleft
        self._queue: deque[str] = deque()

    def enqueue(self, application_id: str) -> None:
        """Add a new application ID to the rear of the queue in O(1)."""
        if application_id not in self._queue:
            self._queue.append(application_id)

    def dequeue(self) -> Optional[str]:
        """Remove and return the oldest pending application ID in O(1)."""
        if not self._queue:
            return None
        return self._queue.popleft()

    def requeue_front(self, application_id: str) -> None:
        """Restore an application ID to the front of the queue (used by Undo) in O(1)."""
        if application_id not in self._queue:
            self._queue.appendleft(application_id)

    def peek(self) -> Optional[str]:
        """Inspect the next application ID without removing it in O(1)."""
        return self._queue[0] if self._queue else None

    def to_list(self) -> list[str]:
        """Return snapshot of queue order from front to back."""
        return list(self._queue)

    def __len__(self) -> int:
        return len(self._queue)


class CandidatePriorityQueue:
    """
    3. PRIORITY QUEUE / MAX-HEAP (heapq)
    -------------------------------------------------------------------------
    Ranks matched candidates for a specific job so the highest match score
    is always dequeued first.
    COMMENT HIGHLIGHT: Python's `heapq` implements a binary min-heap, so we
    store negated scores `(-score, tie_breaker, payload)` to simulate a max-heap.
    Time Complexity:
        - push: O(log n)
        - pop:  O(log n)
        - peek: O(1)
    Space Complexity: O(n) for n ranked candidates.
    """

    def __init__(self) -> None:
        self._heap: list[tuple[float, int, dict[str, Any]]] = []
        self._counter: int = 0

    def push(self, score: float, candidate_payload: dict[str, Any]) -> None:
        """Insert candidate with priority = match score in O(log n)."""
        self._counter += 1
        # Negate score so largest match score sits at heap root index 0
        heapq.heappush(self._heap, (-float(score), self._counter, candidate_payload))

    def pop(self) -> Optional[dict[str, Any]]:
        """Pop and return the highest-scoring candidate in O(log n)."""
        if not self._heap:
            return None
        neg_score, _, payload = heapq.heappop(self._heap)
        return {**payload, "priority_score": round(-neg_score, 2)}

    def drain_ranked(self) -> list[dict[str, Any]]:
        """Extract all candidates sorted from highest to lowest score in O(n log n)."""
        ranked: list[dict[str, Any]] = []
        while self._heap:
            item = self.pop()
            if item is not None:
                ranked.append(item)
        return ranked

    def peek(self) -> Optional[dict[str, Any]]:
        """Inspect top-ranked candidate without popping in O(1)."""
        if not self._heap:
            return None
        neg_score, _, payload = self._heap[0]
        return {**payload, "priority_score": round(-neg_score, 2)}

    def __len__(self) -> int:
        return len(self._heap)


@dataclass
class HistoryAction:
    """Immutable snapshot record stored inside the Undo Stack."""

    action_type: str  # e.g., "UPDATE_APPLICANT", "UPDATE_STATUS", "SCREEN_NEXT"
    target_id: str
    previous_state: dict[str, Any]
    description: str
    timestamp: str


class ActionHistoryStack:
    """
    4. LIFO STACK (Python list)
    -------------------------------------------------------------------------
    Maintains an Undo history stack for recent applicant profile edits and
    application status transitions (Last-In, First-Out).
    Time Complexity:
        - push (list.append): O(1) amortized
        - pop  (list.pop):    O(1)
        - peek (stack[-1]):   O(1)
    Space Complexity: O(k) where k <= max_size (bounded to prevent memory bloat).
    """

    def __init__(self, max_size: int = 50) -> None:
        self._stack: list[HistoryAction] = []
        self.max_size = max_size

    def push(self, action: HistoryAction) -> None:
        """Push an undoable state snapshot onto the top of the stack in O(1)."""
        if len(self._stack) >= self.max_size:
            self._stack.pop(0)
        self._stack.append(action)

    def pop(self) -> Optional[HistoryAction]:
        """Pop and return the most recent action for rollback in O(1)."""
        if not self._stack:
            return None
        return self._stack.pop()

    def peek(self) -> Optional[HistoryAction]:
        """Inspect the most recent action without removing it in O(1)."""
        return self._stack[-1] if self._stack else None

    def to_list(self) -> list[dict[str, Any]]:
        """Return recent actions from newest (top) to oldest."""
        return [
            {
                "action_type": a.action_type,
                "target_id": a.target_id,
                "description": a.description,
                "timestamp": a.timestamp,
            }
            for a in reversed(self._stack)
        ]

    def __len__(self) -> int:
        return len(self._stack)
