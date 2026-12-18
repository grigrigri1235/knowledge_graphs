class ReturnBook:
    @staticmethod
    def get_info():
        return {"type": "function", "function": {"name": "return_book", "description": 'Take a loaned book back. Marks the loan as returned.',
                "parameters": {"type": "object", "properties": {"loan_id": {"type": "string"}},
                               "required": ['loan_id']}}}
