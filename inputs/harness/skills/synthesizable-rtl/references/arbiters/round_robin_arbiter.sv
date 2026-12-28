// =================================================================================================
//  round_robin_arbiter
//
//  Chooses one of several requests, each in its turn.
// =================================================================================================
//  Use        A resource that several blocks share, such as a bus, a memory port or the input of a
//             FIFO.
//  Not for    A request that must always go first. Requests from other clocks: cross them first.
//
//  Ports      request has one bit per block. grant has the bit of the chosen one at 1, and is 0
//             without a request. Raise accept in the cycle where the resource serves the chosen
//             one: the turn then goes to the next.
//  Latency    None: grant answers request in the same cycle.
//  Rate       One choice per cycle.
//
//  Limits     Until accept, grant stays on the same block as long as its request stays high. A
//             block that holds its request waits for each of the others once at most.
//  Reset      rst_n, asserted at any time and released on an edge of clk. The block 0 then goes
//             first.
//  Timing     grant follows request through two choices, without a register in between.
//
//  Left out   Priorities, weights, and the number of the chosen block: grant selects the data with
//             an and-or.
// =================================================================================================

module round_robin_arbiter #(
  parameter int unsigned Requests = 2  // 1 or more
) (
  input  logic                clk,
  input  logic                rst_n,

  // One bit per block
  input  logic [Requests-1:0] request,
  output logic [Requests-1:0] grant,
  input  logic                accept
);

  if (Requests < 1) begin : g_check_requests
    $error("Requests must be 1 or more");
  end

  // Each block at 1 in turn comes before the others. After an accept, only the blocks above the chosen one stay at 1,
  // so the choice goes up from block to block, and starts again at the bottom.
  logic [Requests-1:0] turn;   // the blocks that go first in this cycle
  logic [Requests-1:0] first;  // the requests of these blocks, or all of them if there is none
  logic [Requests-1:0] below;  // the blocks below the chosen one

  // x & (~x + 1) keeps the lowest bit at 1 of x, and nothing else.
  assign first  = ((request & turn) != '0) ? (request & turn) : request;
  assign grant  = first & (~first + Requests'(1));
  assign below = grant - Requests'(1);

  // Without accept, the chosen block stays the first of its turn, so that a new request cannot take its place.
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n)           turn <= '0;
    else if (grant != '0) turn <= accept ? ~(below | grant) : ~below;
  end

endmodule
