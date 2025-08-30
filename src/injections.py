from trainerbase.codeinjection import AllocatingCodeInjection, MultipleCodeInjection
from trainerbase.process import pm

from memory import (
    focused_entity_address,
    last_updated_stat_address,
    last_used_item_count_address,
)

update_last_updated_stat_pointer = AllocatingCodeInjection(
    pm.base_address + 0x391BC3,
    f"""
        add [edi], eax
        mov [{last_updated_stat_address.base_address}], edi

        ; should be `jmp Gothic2.exe + 0x391997`
        push {pm.base_address + 0x391997}
        ret
    """,
    original_code_length=7,
)

gothic2_update_last_used_item_count_pointer = MultipleCodeInjection(
    AllocatingCodeInjection(
        pm.base_address + 0x76CA8,
        f"""
            mov [{last_used_item_count_address.base_address}], eax
            mov ecx, [eax + 0x32C]
        """,
        original_code_length=6,
    ),
    AllocatingCodeInjection(
        pm.base_address + 0x30CED0,
        f"""
            mov [{last_used_item_count_address.base_address}], esi
            mov [esi + 0x32C], edx
        """,
        original_code_length=6,
    ),
    AllocatingCodeInjection(
        pm.base_address + 0x30C86D,
        f"""
            mov [{last_used_item_count_address.base_address}], edi
            add [edi + 0x32C], ecx
        """,
        original_code_length=6,
    ),
)

gothic1_update_last_used_item_count_pointer = MultipleCodeInjection(
    AllocatingCodeInjection(
        pm.base_address + 0x26D3AB,
        f"""
            mov [{last_used_item_count_address.base_address}], esi
            sub [esi + 0x2E4], ebp
        """,
        original_code_length=6,
    ),
    AllocatingCodeInjection(
        pm.base_address + 0x6FF9A,
        f"""
            mov [{last_used_item_count_address.base_address}], eax
            mov [eax + 0x2E4], ecx
        """,
        original_code_length=6,
    ),
)

gothic2_update_focused_entity_pointer = AllocatingCodeInjection(
    pm.base_address + 0x334058,
    f"""
        mov [{focused_entity_address.base_address}], edi
        mov [esi + 0x9AC], edi
    """,
    original_code_length=6,
)

gothic1_update_focused_entity_pointer = AllocatingCodeInjection(
    pm.base_address + 0x2911D0,
    f"""
        mov [{focused_entity_address.base_address}], esi
        mov [edi + 0x9E4], esi
    """,
    original_code_length=6,
)
