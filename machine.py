from copy import deepcopy
from dataclasses import dataclass
from typing import Dict, List, Tuple, Generator, Optional

class Quadruple:
    """Represents a Turing machine quadruple encoding a state transition rule.
    
    Attributes:
        state: Current state identifier (string)
        condition: Symbol to match on tape ('0', '1' or 'any')
        action: Operation to perform ('0', '1', 'L', or 'R')
        new_state: Next state identifier after transition
    """

    def __init__(self, q: str):
        """Initializes a quadruple from a space-delimited string.
        
        Args:
            q: String in format "state condition action new_state"
        
        Raises:
            AssertionError: If condition is not '0'/'1' or action is invalid
        """
        x = q.split(' ')
        self.state = x[0]
        self.condition = x[1]
        self.action = x[2].upper()
        self.new_state = x[3]
        
        assert self.condition in ['0', '1', 'any']
        assert self.action in ['0', '1', 'L', 'R']
    @staticmethod
    def from_tuple(state : str,condition: str,action: str,new_state: str):
        return Quadruple(f"{state} {condition} {action} {new_state}")
    def __str__(self) -> str:
        """Returns human-readable string representation of the quadruple."""
        return f"{self.state} {self.condition} {self.action} {self.new_state}"
    
    def __repr__(self) -> str:
        """Returns unambiguous string representation (same as __str__)."""
        return self.__str__()


@dataclass
class TuringMachineStep:
    """Represents a single step in Turing machine execution.
    
    Attributes:
        quad: Quadruple executed in this step (None for initial/halt states)
        tape: Current tape configuration as list of integers (0s and 1s)
        halt: True if machine has halted after this step
        pos: machine cursor position
    """
    quad: Optional[Quadruple]
    tape: List[int]
    halt: bool
    pos: int


class TuringMachine:
    """Simulates a Turing machine defined by quadruple transition rules.
    
    Attributes:
        quadruples: List of parsed Quadruple objects
        states: Set of all states appearing in transitions
        state_and_condition_2_quadruple: 
            Mapping from (state, condition) tuples to unique Quadruple objects
        initial_state: Starting state identifier
        halt_state: Halting state identifier
    """

    def __init__(
        self,
        quadruples: List[str],
        initial_state: Optional[str] = None,
        halt_state: List[str] = []
    ):
        """Initializes Turing machine from transition rules.
        
        Args:
            quadruples: List of transition rules in "state cond action new_state" format. I advice you not to use underscores '_' when you design turing machines by hand, for other automation methods depend on this symbol
            initial_state: Explicit starting state (uses first unreachable state if empty)
            halt_state: Explicit halting states (uses states without father transactions if empty)
        
        Raises:
            ValueError: If duplicate transitions exist for same (state, condition) pair
            AssertionError: If explicit initial/halt states aren't present in transitions
        """
        self.quadruples = [Quadruple(q) for q in set(quadruples)]
        
        any_quads = [q for q in self.quadruples if q.condition=='any']
        for anyq in any_quads:
            self.quadruples.append(Quadruple(f"{anyq.state} 0 {anyq.action} {anyq.new_state}"))
            self.quadruples.append(Quadruple(f"{anyq.state} 1 {anyq.action} {anyq.new_state}"))
            self.quadruples.remove(anyq)
        
        self.states = set([q.state for q in self.quadruples]).union(
            set([q.new_state for q in self.quadruples])
        )
        
        # Build transition map with uniqueness validation
        self.state_and_condition_2_quadruple: Dict[Tuple[str, str], Quadruple] = {}
        for q in self.quadruples:
            key = (q.state, q.condition)
            if key in self.state_and_condition_2_quadruple:
                exists = self.state_and_condition_2_quadruple[key]
                raise ValueError(
                    f"Multiple transitions for {key}: {exists} and {q}"
                )
            self.state_and_condition_2_quadruple[key] = q
        
        # Determine initial/halt states
        if initial_state is not None:
            assert initial_state in [q.state for q in self.quadruples], \
                "Initial state must appear in transition rules"
        else:
            # states that is unreachable from any other state
            sources = list(self.states.difference(set([q.new_state for q in self.quadruples])))
            if len(sources)>1:
                raise ValueError(f"Cannot determine initial state because there is multiple candidates for it: {sources}")
            if len(sources)==0:
                raise ValueError("Cannot find any suitable initial state")
            initial_state = sources[0]
            
        if len(halt_state)>0:
            for h in halt_state:
                assert h in [q.new_state for q in self.quadruples], \
                "Halt state must appear as target in transition rules"
        else:
            # states that does not have further transitions is considered as halt states
            halt_state = list(self.states.difference(set([q.state for q in self.quadruples])))
            
        self.initial_state = initial_state
        self.halt_state = halt_state

    def rename_states(self,pairs : Dict[str,str]):
        """
        Returns new state machine with renamed states according to passed dict
        """
        halts = self.halt_state.copy()
        init = str(self.initial_state)
        quads = deepcopy(self.quadruples)
        for i in range(len(halts)):
            if halts[i] in pairs:
                halts[i] = pairs[halts[i]]
        if init in pairs:
            init = pairs[init]
        for q in quads:
            if q.state in pairs:
                q.state = pairs[q.state]
            if q.new_state in pairs:
                q.new_state = pairs[q.new_state]
        quads = [str(q) for q in quads]
        return TuringMachine(quads,initial_state=init,halt_state=halts)
    
    def drop_halt_states(self,states : List[str]):
        """
        Returns copy of current turing machine where halt states does not contain passed `states`
        """
        quads = [str(q) for q in self.quadruples]
        return TuringMachine(quads,initial_state=self.initial_state,halt_state=[h for h in self.halt_state if h not in states])
    
    def execute(self,tape : List[int],pos : int = 0,halt_on_undefined_action: bool = False):
        return [i for i in self.run(tape,pos,halt_on_undefined_action,copy_tape_on_step=False)][-1]
    
    def run(
        self,
        tape: List[int],
        pos: int = 0,
        halt_on_undefined_action: bool = False,
        copy_tape_on_step=True
    ) -> Generator[TuringMachineStep, None, None]:
        """Executes Turing machine as generator yielding each execution step.
        
        Args:
            tape: Initial tape configuration (list of 0s/1s)
            pos: Starting head position (default: 0)
            halt_on_undefined_action: 
                If True, halts when encountering undefined transitions instead of raising error
            copy_tape_on_step:
                Copy tape each execution step or not for `TuringMachineStep` object
        
        Yields:
            TuringMachineStep objects containing:
            - Executed quadruple (None for initial/halt steps)
            - Current tape state
            - Halt flag (True after final step)
        
        Raises:
            RuntimeError: If undefined transition encountered and halt_on_undefined_action=False
        """
        tape = list(tape)  # Create mutable copy
        state = self.initial_state
        quad = None
        
        # in case when pos larger than tape size
        if pos>=len(tape):
            tape.extend([0]*(pos-len(tape)+1))
        assert pos>=0,"pos must be non-negative"
        
        get_tape = (lambda x: x.copy()) if copy_tape_on_step else (lambda x: x)
            
        
        while state not in self.halt_state:
            cell = str(tape[pos])
            key = (state, cell)
            
            # Handle undefined transitions
            if key not in self.state_and_condition_2_quadruple:
                if halt_on_undefined_action:
                    yield TuringMachineStep(quad, get_tape(tape), True,pos)
                    return
                raise RuntimeError(
                    f"Undefined transition for (state={state}, symbol={cell}). "
                    "No matching quadruple found."
                )
            
            quad = self.state_and_condition_2_quadruple[key]
            state = quad.new_state
            
            # Execute action
            match quad.action:
                case '0':
                    tape[pos] = 0
                case '1':
                    tape[pos] = 1
                case 'L':
                    pos -= 1
                    if pos < 0:
                        tape.insert(0, 0)
                        pos = 0
                case 'R':
                    pos += 1
                    if pos >= len(tape):
                        tape.append(0)
            
            yield TuringMachineStep(quad, get_tape(tape), False,pos)
        
        # Final halting step
        yield TuringMachineStep(quad, get_tape(tape), True,pos)

