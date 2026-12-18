class BorrowBook:
    @staticmethod
    def get_info():
        return {"type": "function", "function": {"name": "borrow_book", "description": 'Lend a book to a member. Creates a new loan for the member and the book.',
                "parameters": {"type": "object", "properties": {"member_id": {"type": "string"}, "book_id": {"type": "string"}},
                               "required": ['member_id', 'book_id']}}}
