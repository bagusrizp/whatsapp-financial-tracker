"""Command word to handler table. Bilingual keys, one handler per family."""
from app.commands.entries import handle_expense, handle_income
from app.commands.maintenance import handle_init, handle_reset
from app.commands.pockets import handle_pocket
from app.commands.reports import handle_report
from app.commands.savings import handle_save, handle_withdraw

COMMAND_MAP: dict[str, object] = {
    "expense":      handle_expense,
    "pengeluaran":  handle_expense,
    "keluar":       handle_expense,
    "income":       handle_income,
    "pemasukan":    handle_income,
    "masuk":        handle_income,
    "save":         handle_save,
    "tabung":       handle_save,
    "simpan":       handle_save,
    "withdraw":     handle_withdraw,
    "ambil":        handle_withdraw,
    "tarik":        handle_withdraw,
    "report":       handle_report,
    "laporan":      handle_report,
    "ringkasan":    handle_report,
    "pocket":       handle_pocket,
    "kantong":      handle_pocket,
    "menu":         None,
    "help":         None,
    "bantuan":      None,
    "init":         handle_init,
    "reset":        handle_reset,
    "hapus":        handle_reset,
}
