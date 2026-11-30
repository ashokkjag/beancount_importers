"""
CSV Importer for ICICIBank, India.
"""

__copyright__ = "Copyright (C) 2025 Ashok Kumar Jagadeeswaran"
__license__ = "GNU AGPLv3"


from beancount.core import data, amount, flags
from beancount.core.amount import D
import beangulp

from dateutil.parser import parse

import re
import csv
import datetime

class Importer(beangulp.Importer):

    def __init__(self, currency, account):
        self.currency = currency
        self.account_root = account

    def identify(self, filepath):
        if re.search("icici.*xls$", filepath):
            return True 
        return False

    def filename(self, filepath):
        return 'icicibank.{}.xls'.format(self.file_date(filepath))

    def account(self, _):
        return self.account_root

    def date(self, filepath):
        
        transactions = self.fetch_transactions(filepath)
        
        reader = csv.DictReader(transactions)
        
        for row in reader:
            date= row['Value Date']
        
        return parse(date, dayfirst=True).date()
    
    def fetch_transactions(self, filepath):
        import xlrd
        import re

        transactions = []

        workbook = xlrd.open_workbook(filepath)
        sheet = workbook.sheet_by_index(0)
        last_col = sheet.ncols - 1

        for rownum in range(sheet.nrows): 
            if sheet.row_values(rownum)[last_col] != '':
                transaction = ",".join(sheet.row_values(rownum)[1:])
                transaction = re.sub(r'\s+', ' ', transaction)
                transactions.append(transaction)
                
        transactions[0] = transactions[0].replace(' (INR )', '')
        
        return transactions

    def extract(self, filepath, existing):
        entries = []
        index = 0
        transactions = self.fetch_transactions(filepath)
        
        for index, row in enumerate(csv.DictReader(transactions)):
            meta = data.new_metadata(filepath, index)
            date = parse(row['Transaction Date'], dayfirst=True).date()
            narration=f"({row['Transaction Remarks'].strip()})"
            debit_amt = D(row['Withdrawal Amount(INR)'])
            credit_amt = D(row['Deposit Amount(INR)'])
            amt = credit_amt - debit_amt

            txn = data.Transaction(
                meta,
                date,
                flags.FLAG_OKAY, #flag
                None, #payee
                narration,
                data.EMPTY_SET, # tags
                data.EMPTY_SET, # links
                [
                    data.Posting(self.account_root, 
                                    amount.Amount(D(amt), self.currency),
                                    None, None, None, None)
                ]
            )

            entries.append(txn)

        if index:
            balance = row['Balance(INR)']
            entries.append(
                data.Balance(meta, 
                            date + datetime.timedelta(days=1),
                            self.account_root,
                            amount.Amount(D(balance), self.currency),
                            None, None))

        return entries


