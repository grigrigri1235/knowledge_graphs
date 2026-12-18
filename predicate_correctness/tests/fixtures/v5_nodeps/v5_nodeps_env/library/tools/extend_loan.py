class ExtendLoan:
    @staticmethod
    def get_info():
        return {"type": "function", "function": {"name": "extend_loan", "description": 'Move the due date of an open loan by a number of days.',
                "parameters": {"type": "object", "properties": {"loan_id": {"type": "string"}, "days": {"type": "integer"}},
                               "required": ['loan_id', 'days']}}}
