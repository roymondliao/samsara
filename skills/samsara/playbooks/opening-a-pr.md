# Prepare or open a pull request

Identify the destination repository, base, head repository and branch, and intended commits. For a stack, use the intended parent as the base. Check contribution rules and the full change against the base. Keep unrelated work out. Report local changes absent from the proposed head.

## Write for the reviewer

Use the requested template or the target project's applicable template, including `.github/pull_request_template.md`. Check the target's own version and instructions when a fork or branch changes the template. Preserve required fields, language and title conventions. If none applies, use the [bundled template](../references/pull-request-template.md).

Mark only matching types. Explain the user-visible effect, scope and consequential tradeoffs. Give reproducible steps with expected outcomes and list actual results separately, tied to the tested revision. Include the failing case for a fix, remaining gaps and any migration. Remove example text. Leave unsupported attestations unchecked.

**Writing or previewing the description ends with text.** A request for a draft PR on the host is a publication request. Clarify if that distinction is unclear.

## Publish within scope

1. Match the head repository, branch and base. Reuse an open PR and report discrepancies. For a closed or merged match, distinguish an earlier delivery from a retry by comparing commits and remaining changes. Never duplicate a completed request or silently edit, retarget or reopen a PR.
2. Apply the [sharing checks](security-review.md) to outgoing history, metadata, body and attachments **before** any push or publication. Respect explicit limits on commits and pushes. Publish only the intended branch to the confirmed remote. If the remote head differs, reconcile before proceeding.
3. Use the requested host tool, following the [GitHub guide](../references/github.md) on GitHub. Respect draft or ready intent. For an ordinary open request, follow project defaults or open ready for review. Never represent missing evidence as passing.
4. Read back the URL, base, head SHA, draft state and body. Report differences. If the response is lost, [reconcile](resume.md) before retrying. Stop at the link unless the user also requested [follow-up](babysit.md).
