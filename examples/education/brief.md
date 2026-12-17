Build an offline AI education prototype in product.py with Python standard library. Use synthetic text and an explicit deterministic mock generation provider. No network calls or actual student data.
Implement lesson(text) that trims the input, rejects blank or non-string documents with ValueError and returns a list of one question per nonempty line. Each question is a dict with prompt and exact source line in source. Give each prompt a source citation.
Implement progress(results) returning (number_correct, number_attempted) for a list of strictly boolean results. Empty input yields (0, 0), invalid entries raise ValueError.
Include a local command line demo with clear output and privacy-safe operational counters. Test failures, grounded output and progress boundaries.
