# Contributing

Start with an observed failure. Describe the decision that went wrong, the smallest reproducible example, and one nearby request the change must leave alone. Use invented inputs. Do not attach personal records, original logs, workspace paths or raw conversations.

## Keep the package small

- Choose one owner for each rule. New domain material belongs in its domain. Keep optional detail behind a direct resource link.
- Keep the seven entry names stable. Cover each with three positive and two negative routing assertions. Include a meaningful counterexample for behavior changes.
- Compare the same cases under the same budget. Show denominators, false positives, time, and the limits of the evidence. Explain any growth. A shorter solution that preserves observed behavior is preferable.
- Preserve the full MIT notice in every portable directory. Identify the author, source and redistribution terms of outside contributions. Do not introduce external code or data without a separate review.

## What the repository checker accepts

Use a trusted Python 3.10+ interpreter and a reviewed copy of the checker. Do not run code from an unreviewed checkout. The checker reads a stable local tree. OS isolation and host policy are separate controls.

| Surface | Supported subset |
| --- | --- |
| Distribution | Exact manifest inside the checker. UTF-8, LF, no BOM. Only ordinary, single-link files. No symlinks, nested repositories, device names or extra files. |
| Frontmatter | Flat, unique `name`, `description` and optional `license`. One plain scalar or JSON-quoted string per line. Package names are lowercase ASCII words separated by single hyphens. |
| Markdown | Inline links to exact relative filenames. Root documentation may cite HTTPS sources. Single backtick spans and triple backtick fences on their own lines. No reference links, fragments, HTML or parent paths. External URLs are not fetched. |
| JSON | Unique keys and finite values. The plan checker implements the field types, local references and constraints used by its bundled schema, plus semantic checks. It is not a general schema engine. |
| Python | Parsed for syntax and string constants. No code execution, import resolution or proof of safety. Test behavior separately on reviewed files. |

The entry soft limits are 110 lines, 12,000 body bytes and 1,024 header bytes. Review supporting files above 80,000 bytes. Hard limits are 500 lines and 24,000 body bytes, 128,000 bytes per file, 200,000 bytes per package. Review the reasons before changing limits or the manifest. The checker pins the exact LF license text by digest.

## Review a candidate

Use [the evaluation protocol](evals/README.md) and a fresh, disconnected export of each package. Verify that a different working directory can read all assets. Run the core example, a negative example and malformed input. Compare file inventories before and after. A file check alone cannot verify integration with a particular host.

External private policy is mandatory for both repository privacy modes. Supply an explicit path outside the checkout. The policy is UTF-8 JSON with three nonempty arrays.

| Field | Meaning |
| --- | --- |
| `terms` | Private project names, local aliases, sensitive account identifiers and other forbidden strings |
| `sha256` | Lowercase SHA-256 fingerprints of known restricted files or protected canary material |
| `identities` | Approved public Git identities in the form `Name <address>` with an ID-based GitHub noreply address |

Do not commit the policy, test secrets or a raw report. Keep any exceptions narrow and auditable. The checker names a rule and safe location without echoing matching content.

```sh
python -I -B tools/check_repo.py --root . --stage --policy "$PRIVATE_POLICY" --json
python -I -B tools/check_repo.py --root . --release --policy "$PRIVATE_POLICY" --json
```

The first checks a complete index before committing. The second also requires a committed tree matching that index. Both inspect the worktree including ignored and hidden entries, literal staged blobs, local heads and tags, every reachable commit tree and path, messages and public Git identities. Git metadata is read through local Git commands. Local reflogs, unreachable objects, unrelated machines and online copies are outside this scope.

Use a complete ordinary repository with no alternates, replacement refs, extra ref namespaces, submodules, large-file pointers or unsupported signature headers. History above 64 million bytes of unique objects requires a separate review. A missing capability or partial scan cannot give clearance.

Generic detectors cover common local path forms, email addresses, identifiers, log headers and credential patterns. They can miss semantic disclosures, encodings or unfamiliar formats. Inspect every file, diff, license and public identity. If the current tree is clean but a private detail remains in history, stop. Obtain separate authority for remediation.

Review the exact commit, destination, visibility, branch and possible automation with the owner before publication. Repository creation, upload, releases and deployments are distinct actions. No script here publishes anything.
