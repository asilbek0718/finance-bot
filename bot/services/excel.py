import os
from datetime import datetime
from bot.utils.i18n import t

try:
    import pandas as pd
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    EXCEL_ENABLED = True
except ImportError:
    EXCEL_ENABLED = False

def clean_category(category: str) -> str:
    """Clean long or messy category strings to keep it short and professional."""
    if not category:
        return t("other")
    
    cat_lower = category.lower()
    # Map to clean known categories
    known_categories = ['ovqat', 'taksi', 'transport', 'kiyim', 'ijara', 'internet', 'telefon', "o'yin"]
    for known in known_categories:
        if known in cat_lower:
            return known.capitalize()
            
    # Fallback: Use the first word capitalized
    words = category.strip().split()
    if words:
        clean = words[0].capitalize()
        if len(clean) > 15:
            return clean[:12] + "..."
        return clean
        
    return t("other")

def generate_excel_report(transactions: list, user_id: int) -> str:
    """
    Generate a BEAUTIFUL, readable Excel report that looks like a real financial product.
    Returns the path to the generated file.
    """
    if not EXCEL_ENABLED:
        raise RuntimeError("pandas or openpyxl module is not installed.")
        
    if not transactions:
        return None

    # Convert list of aiosqlite.Row to list of dicts
    data = []
    total_income = 0
    total_expense = 0

    for txn in transactions:
        t_dict = dict(txn)
        amount = int(float(t_dict['amount']))
        
        if t_dict['type'] == 'income':
            total_income += amount
        elif t_dict['type'] == 'expense':
            total_expense += amount
            
        # Parse date and format it cleanly
        date_val = t_dict['created_at']
        if isinstance(date_val, str):
            try:
                # SQLite timestamp default format
                d_obj = datetime.strptime(date_val, "%Y-%m-%d %H:%M:%S")
                date_val = d_obj.strftime("%Y-%m-%d %H:%M")
            except ValueError:
                pass
        
        display_type = t("income") if t_dict['type'] == 'income' else t("expense")
        data.append({
            t("excel_date"): date_val,
            t("excel_type"): display_type,
            t("excel_amount"): amount,
            t("excel_category"): clean_category(t_dict['category']),
            t("excel_description"): t_dict['description'] if t_dict['description'] else ""
        })

    net_profit = total_income - total_expense

    # Create DataFrame
    df = pd.DataFrame(data)

    # File path
    os.makedirs('reports', exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = f"reports/report_{user_id}_{timestamp}.xlsx"

    # Use ExcelWriter to format
    with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Transactions', startrow=0)
        
        workbook = writer.book
        worksheet = writer.sheets['Transactions']

        # --- STYLES DEFINITION ---
        
        # Fonts
        header_font = Font(bold=True, color="FFFFFF")
        bold_font = Font(bold=True)
        income_font = Font(color="00B050", bold=True)
        expense_font = Font(color="FF0000", bold=True)
        
        # Fills
        header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid") # Deep Blue
        stripe_fill = PatternFill(start_color="F9F9F9", end_color="F9F9F9", fill_type="solid") # Very Light Gray
        
        # Alignments
        center_align = Alignment(horizontal="center", vertical="center")
        right_align = Alignment(horizontal="right", vertical="center")
        left_align_wrap = Alignment(horizontal="left", vertical="center", wrap_text=True)
        
        # Borders
        thin_border = Border(
            left=Side(style='thin', color='D9D9D9'),
            right=Side(style='thin', color='D9D9D9'),
            top=Side(style='thin', color='D9D9D9'),
            bottom=Side(style='thin', color='D9D9D9')
        )

        # Freeze Header
        worksheet.freeze_panes = 'A2'

        # --- FORMAT HEADER ---
        for col in range(1, 6):
            cell = worksheet.cell(row=1, column=col)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = center_align
            cell.border = thin_border

        # --- FORMAT DATA ROWS ---
        for row in range(2, len(data) + 2):
            is_striped = (row % 2 == 1) # Alternating rows
            
            # Date
            c_date = worksheet.cell(row=row, column=1)
            c_date.alignment = center_align
            c_date.border = thin_border
            if is_striped: c_date.fill = stripe_fill
            
            # Type
            c_type = worksheet.cell(row=row, column=2)
            c_type.alignment = center_align
            c_type.border = thin_border
            if c_type.value == t("income"):
                c_type.font = income_font
            else:
                c_type.font = expense_font
            if is_striped: c_type.fill = stripe_fill
                
            # Amount
            c_amount = worksheet.cell(row=row, column=3)
            c_amount.alignment = right_align
            c_amount.border = thin_border
            c_amount.font = bold_font
            c_amount.number_format = '# ##0' # Space as thousand separator
            if is_striped: c_amount.fill = stripe_fill
            
            # Category
            c_cat = worksheet.cell(row=row, column=4)
            c_cat.alignment = center_align
            c_cat.border = thin_border
            if is_striped: c_cat.fill = stripe_fill
            
            # Description
            c_desc = worksheet.cell(row=row, column=5)
            c_desc.alignment = left_align_wrap
            c_desc.border = thin_border
            if is_striped: c_desc.fill = stripe_fill

        # --- COLUMN WIDTHS ---
        worksheet.column_dimensions['A'].width = 18 # Date
        worksheet.column_dimensions['B'].width = 15 # Type
        worksheet.column_dimensions['C'].width = 18 # Amount
        worksheet.column_dimensions['D'].width = 20 # Category
        worksheet.column_dimensions['E'].width = 45 # Description (Wrap text handles long text)

        # --- SUMMARY SECTION ---
        summary_start_row = len(data) + 4
        
        # Merge Header
        worksheet.merge_cells(start_row=summary_start_row, start_column=3, end_row=summary_start_row, end_column=4)
        sum_header = worksheet.cell(row=summary_start_row, column=3, value=t("excel_financial_summary"))
        sum_header.font = Font(bold=True, size=12, color="FFFFFF")
        sum_header.fill = PatternFill(start_color="3B3838", end_color="3B3838", fill_type="solid") # Dark Gray
        sum_header.alignment = center_align
        
        # Total Income
        worksheet.cell(row=summary_start_row+1, column=3, value=t("excel_total_income")).font = bold_font
        inc_cell = worksheet.cell(row=summary_start_row+1, column=4, value=total_income)
        inc_cell.font = income_font
        inc_cell.number_format = '# ##0'
        inc_cell.alignment = right_align
        
        # Total Expense
        worksheet.cell(row=summary_start_row+2, column=3, value=t("excel_total_expense")).font = bold_font
        exp_cell = worksheet.cell(row=summary_start_row+2, column=4, value=total_expense)
        exp_cell.font = expense_font
        exp_cell.number_format = '# ##0'
        exp_cell.alignment = right_align
        
        # Net Profit
        worksheet.cell(row=summary_start_row+3, column=3, value=t("excel_net_profit")).font = bold_font
        net_cell = worksheet.cell(row=summary_start_row+3, column=4, value=net_profit)
        net_cell.number_format = '# ##0'
        net_cell.alignment = right_align
        if net_profit >= 0:
            net_cell.font = income_font
        else:
            net_cell.font = expense_font

        # Apply borders to summary box
        for r in range(summary_start_row, summary_start_row+4):
            for c in range(3, 5):
                cell = worksheet.cell(row=r, column=c)
                
                b_top = Side(style='medium', color='000000') if r == summary_start_row else Side(style='thin', color='D9D9D9')
                b_bottom = Side(style='medium', color='000000') if r == summary_start_row+3 else Side(style='thin', color='D9D9D9')
                b_left = Side(style='medium', color='000000') if c == 3 else Side(style='thin', color='D9D9D9')
                b_right = Side(style='medium', color='000000') if c == 4 else Side(style='thin', color='D9D9D9')
                
                cell.border = Border(top=b_top, bottom=b_bottom, left=b_left, right=b_right)

    return file_path
