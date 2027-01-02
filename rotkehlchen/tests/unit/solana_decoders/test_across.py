from typing import TYPE_CHECKING

import pytest

from rotkehlchen.assets.asset import Asset
from rotkehlchen.chain.evm.decoding.across.constants import CPT_ACROSS
from rotkehlchen.fval import FVal
from rotkehlchen.history.events.structures.solana_event import SolanaEvent
from rotkehlchen.history.events.structures.types import HistoryEventSubType, HistoryEventType
from rotkehlchen.serialization.deserialize import deserialize_tx_signature
from rotkehlchen.tests.utils.solana import get_decoded_events_of_solana_tx
from rotkehlchen.types import SolanaAddress, TimestampMS

if TYPE_CHECKING:
    from rotkehlchen.chain.solana.node_inquirer import SolanaInquirer


@pytest.mark.vcr
@pytest.mark.parametrize('solana_accounts', [['7T8ckKtdc5DH7ACS5AnCny7rVXYJPEsaAbdBri1FhPxY']])
def test_across_fill_from_arbitrum(
        solana_inquirer: SolanaInquirer,
        solana_accounts: list[SolanaAddress],
) -> None:
    signature = deserialize_tx_signature('3bg38hZgFD5xwnwf3gj3oik8F22kF3GtKZmQd3bj1syK7b9GCNqbGKnir4XuhjUXhpe4qQbeYPZjCzowLUH17Rx1')  # noqa: E501
    events = get_decoded_events_of_solana_tx(solana_inquirer=solana_inquirer, signature=signature)
    assert events == [SolanaEvent(
        tx_ref=signature,
        sequence_index=0,
        timestamp=TimestampMS(1762471062000),
        event_type=HistoryEventType.WITHDRAWAL,
        event_subtype=HistoryEventSubType.BRIDGE,
        asset=Asset('solana/token:EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v'),
        amount=FVal('119.656776'),
        location_label=(recipient := solana_accounts[0]),
        notes='Bridge 119.656776 USDC from Arbitrum One to Solana via Across',
        counterparty=CPT_ACROSS,
        address=SolanaAddress('CBG4RpoLqM1KJk9q3d3MeCwE9RgqeAWbwntUREPB1jUF'),
        extra_data={'bridge': {
            'from_chain': 42161,
            'to_chain': 'solana',
            'from_address': '0x56a1A34F0d33788ebA53e2706854A37A5F275536',
            'to_address': recipient,
            'transfer_id': '3982708',
        }},
    )]


@pytest.mark.parametrize(
    ('discriminator_name', 'payload_len'),
    [
        ('FUNDS_DEPOSITED_DISCRIMINATOR', 219),
        ('FILLED_RELAY_DISCRIMINATOR', 391),
    ],
)
def test_across_decode_truncated_event_data(
        discriminator_name: str,
        payload_len: int,
) -> None:
    """Truncated Across Anchor event payloads return default output instead of decoding
    partial slices or failing during address conversion.
    """
    from unittest.mock import MagicMock

    from rotkehlchen.chain.solana.decoding.constants import ANCHOR_EVENT_DISCRIMINATOR
    from rotkehlchen.chain.solana.decoding.structures import (
        DEFAULT_SOLANA_DECODING_OUTPUT,
        SolanaDecoderContext,
    )
    from rotkehlchen.chain.solana.modules.across import constants as across_constants
    from rotkehlchen.chain.solana.modules.across.decoder import AcrossDecoder
    from rotkehlchen.chain.solana.rpc import Signature
    from rotkehlchen.chain.solana.types import SolanaInstruction, SolanaTransaction
    from rotkehlchen.types import Timestamp

    base_tools = MagicMock()
    decoder = AcrossDecoder(
        node_inquirer=MagicMock(),
        base_tools=base_tools,
        msg_aggregator=MagicMock(),
    )
    discriminator: bytes = getattr(across_constants, discriminator_name)
    instruction = SolanaInstruction(
        execution_index=0,
        parent_execution_index=None,
        program_id=across_constants.ACROSS_SPOKE_POOL,
        data=ANCHOR_EVENT_DISCRIMINATOR + discriminator + b'\x00' * payload_len,
        accounts=[],
    )
    transaction = SolanaTransaction(
        fee=5000,
        slot=1,
        success=True,
        signature=Signature.default(),
        block_time=Timestamp(1700000000),
        account_keys=[],
        instructions=[instruction],
    )
    context = SolanaDecoderContext(
        instruction=instruction,
        transaction=transaction,
        decoded_events=[],
        ata_data={},
    )
    output = decoder.decode_bridge(context)
    assert output == DEFAULT_SOLANA_DECODING_OUTPUT
    base_tools.is_tracked.assert_not_called()
