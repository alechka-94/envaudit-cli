# envaudit-cli

`envaudit` compares a `.env` file with a required-key schema and reports
keys that are absent or present with an empty value. It is meant for small
services where a missing variable is discovered only after deploy, an nginx
log shipper being one example.

## What it checks

- Keys listed in the schema are looked up in the env file.
- A missing key is reported as `missing`.
- A key with no value, including `KEY=""`, is reported as `empty`.
- Present keys with values are `ok` and omitted from text output.
- Comments and blank lines in the env file are ignored.
- One matching pair of surrounding quotes is removed from a value.
- Exit code is 0 when all keys are filled, 1 otherwise, 2 on errors.

## Schema format

The schema file is JSON, either a plain list:

```json
["DB_URL", "CACHE_HOST", "LOG_LEVEL"]
```

or an object with a `required` list:

```json
{"required": ["DB_URL", "CACHE_HOST", "LOG_LEVEL"]}
```

## Usage

```sh
python -m envaudit .env .env.example
python -m envaudit .env schema.json --json
python -m envaudit .env schema.json --db audit.sqlite3 --history 5
```

```
missing  CACHE_HOST (not present in env file)
  empty  LOG_LEVEL (present but empty)
```

## Notes and limits

- Values are read as text; types and formats are not validated.
- Only the first assignment for a key is kept; later lines are ignored.
- `--db` stores each run and its findings in a local sqlite file.
- The store is append-only and has no retention policy yet.

## Tests

```sh
python -m unittest discover -s tests
```
