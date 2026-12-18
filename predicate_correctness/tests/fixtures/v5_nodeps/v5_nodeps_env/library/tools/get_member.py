class GetMember:
    @staticmethod
    def get_info():
        return {"type": "function", "function": {"name": "get_member", "description": 'Look up a library member by member id. Returns the member profile and the list of loans.',
                "parameters": {"type": "object", "properties": {"member_id": {"type": "string"}},
                               "required": ['member_id']}}}
