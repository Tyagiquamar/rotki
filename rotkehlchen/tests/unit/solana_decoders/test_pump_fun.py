from unittest.mock import MagicMock

from rotkehlchen.chain.solana.decoding.constants import ANCHOR_EVENT_DISCRIMINATOR
from rotkehlchen.chain.solana.decoding.structures import (
    DEFAULT_SOLANA_DECODING_OUTPUT,
    SolanaDecoderContext,
)
from rotkehlchen.chain.solana.modules.pump_fun.constants import (
    BUY_EVENT_DISCRIMINATOR,
    GET_FEES_DISCRIMINATOR,
    PUMP_FEES_PROGRAM,
    PUMP_FUN_AMM,
)
from rotkehlchen.chain.solana.modules.pump_fun.decoder import PumpFunDecoder
from rotkehlchen.chain.solana.rpc import Signature
from rotkehlchen.chain.solana.types import SolanaInstruction, SolanaTransaction
from rotkehlchen.constants.assets import A_WSOL
from rotkehlchen.fval import FVal
from rotkehlchen.history.events.structures.solana_event import SolanaEvent
from rotkehlchen.history.events.structures.types import HistoryEventSubType, HistoryEventType
from rotkehlchen.types import SolanaAddress, Timestamp, TimestampMS


def test_pump_fun_decode_truncated_buy_event() -> None:
    """Truncated Pump.fun buy event payloads return default output without mutating
    surrounding WSOL spend events into fees.
    """
    base_tools = MagicMock()
    decoder = PumpFunDecoder(
        node_inquirer=MagicMock(),
        base_tools=base_tools,
        msg_aggregator=MagicMock(),
    )
    get_fees_ix = SolanaInstruction(
        execution_index=1,
        parent_execution_index=0,
        program_id=PUMP_FEES_PROGRAM,
        data=GET_FEES_DISCRIMINATOR,
        accounts=[],
    )
    buy_event_ix = SolanaInstruction(
        execution_index=3,
        parent_execution_index=0,
        program_id=PUMP_FUN_AMM,
        data=ANCHOR_EVENT_DISCRIMINATOR + BUY_EVENT_DISCRIMINATOR + b'\x00' * 351,
        accounts=[],
    )
    event = SolanaEvent(
        tx_ref=Signature.default(),
        sequence_index=0,
        timestamp=TimestampMS(1700000000000),
        event_type=HistoryEventType.SPEND,
        event_subtype=HistoryEventSubType.NONE,
        asset=A_WSOL,
        amount=FVal(0),
        location_label=SolanaAddress('11111111111111111111111111111111'),
    )
    transaction = SolanaTransaction(
        fee=5000,
        slot=1,
        success=True,
        signature=Signature.default(),
        block_time=Timestamp(1700000000),
        account_keys=[],
        instructions=[get_fees_ix, buy_event_ix],
    )
    context = SolanaDecoderContext(
        instruction=get_fees_ix,
        transaction=transaction,
        decoded_events=[event],
        ata_data={},
    )
    output = decoder.decode_swap_fees(context)
    assert output == DEFAULT_SOLANA_DECODING_OUTPUT
    assert event.event_subtype == HistoryEventSubType.NONE
    assert event.counterparty is None
