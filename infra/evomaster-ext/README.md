# EvoMaster extension — stateful authorization oracle (fault 970)

Code: `/Users/minhnguyen/IdeaProjects/EvoMaster`, branch `stateful-authz-oracle` on tag `v6.1.1`
(commit `46b99c57f273648389d61614ce660a12e8aa06f3`). The contribution is `git diff v6.1.1..HEAD`.
Results: `infra/em-results/tr2-final-20261126/`. Build, jars, rollback: skill `evomaster-build`. Running: skill `em-batch`.

## 1. What changed

`git diff --stat v6.1.1..HEAD`: 17 commits, 4 files, +1689, 0 deletions, no comments. HEAD `a44d91f478`, pushed to
`origin`. HEAD holds the code of the thesis jar TR2 without the user's `THESIS` comments. TR2 was built from
`9e779c15dd` plus `wip/trim-restore-20261121-tree.patch`, which carries those comments, so line numbers differ between
HEAD and the TR2 tree. That tree stacks three changes on `9e779c15dd`: the logic fix of jar LF with the ND change
(`wip/logic-fix-20261118.md`), the C4 change (`wip/c4-source-status-20261121.md`) and the code cleanup
(`wip/audit-970-54-20261121.md`; tree patch `wip/trim-restore-20261121-tree.patch`). The model file holds the no-duplication model (`infra/gan-nhan/`).
Commit history, the old-to-new hash table of the 2026-11-22 message rewrite, the jar each commit built, and its
self-test: `jars.md`.

| File | + (HEAD `a44d91f478`; code lines without blanks: 4, 42, 1244, 251) | Holds |
|---|---|---|
| `ExperimentalFaultCategory.kt` | 5 | `SECURITY_STATEFUL_AUTHORIZATION(970)` |
| `RestSecurityOracle.kt` | 50 | judgment: `handleStatefulAuthorization()` |
| `RestSecurityBuilder.kt` | 1383 | construction: `addForStatefulAccessControl()`, `buildStatefulAuthzTriple()`, `executeStatefulAuthzTriple()`, Naive Bayes scoring, operator restore, C4 probe |
| `stateful-authz-model.csv` | 251 | Naive Bayes weights, tables `op`, `role`, `victim`, `low`, `high`, `lowstr`, `highstr` (the no-duplication model in HEAD and in jars ND, LF and TR2; M1 up to `9e779c15dd`; M2 in jar M2) |

`statefulTripleUnderEvaluation` is true only while `executeStatefulAuthzTriple` evaluates its own triple, and the
handler returns unless it is true (commit `9021b67cf5`).


## 2. Where it plugs in

The search algorithm is untouched (black-box default: SMARTS).

- **Lifecycle.** `Main.kt` `phaseSecurity()` runs after the search (`if(!config.security) return`) and calls
  `RestSecurityBuilder.applySecurityPhase()`. The phase is time-boxed to `extraPhaseBudgetPercentage × maxTime`.
- **Construction.** `applySecurityPhase()` takes solved tests from the archive, builds `SampleType.SECURITY`
  individuals, runs them and adds them back. `addForStatefulAccessControl()` is wired right after
  `expandWithForbidden()`, so it inherits the 403 evidence and the phase budget.
- **Judgment.** `RestSecurityOracle.analyzeSecurityProperties()` dispatches one `handleXxx()` per oracle.
  `handleStatefulAuthorization()` is modeled on `handleForbiddenOperation` (F206). The security oracle runs only on
  `sampleType == SECURITY` (`AbstractRestFitness.kt:1306`); search-phase tests are never judged.
- **Shared predicate.** `looksLikePermissionReducingTransition` is used by both construction and judgment.
- **Token replay is native.** Auth is a login recipe keyed by user name (`HttpWsAuthenticationInfo.kt`).
  `AuthUtils.getTokens()` logs each user in once per test, before the action loop, and every action reuses that
  token. So `[alice write, superadmin demotes alice, alice write]` sends alice's pre-demotion token twice.
  Cross-test token reuse is a performance cache in `AuthUtils.kt`: reseed before a run.

## 3. How a triple is built

1. **Transition**: a write op with Naive Bayes posterior > 0.5 (`transitionScore > 0`), e.g.
   `PUT /users/{username}/role`, ranked by score with ties in spec order; every such op is tried. The role
   field is the non-path field with the highest role score above zero. Reduced values follow the field kind:
   enum values with `valueScore(low) − valueScore(high) >= 0`, ranked by it, `EVOMASTER` dropped; bool `false`; array `[]`;
   numbers `1, 0, 2`; every role field set to the first reduced value;
   strings from the model's `lowstr` table. A value equal to the victim's current role is skipped, unless the
   model scores that role low. A candidate without a victim field is dropped (jar TR2).
2. **Source**: a guarded write some user was denied (403) and the victim was allowed (2xx). PUT/PATCH first;
   then POST. Ops that pass the transition rule (score > 0) are not sources. A non-2xx source drops the victim;
   401 or 403 also locks the (transition, victim) pair. A 404 transition locks only that pair.
3. **Individual**: `[create?, source(victim), transition(operator → victim reduced), follow-up(victim, same token)]`.
4. **Run and check performed**: VOID unless source 2xx, transition 2xx, follow-up has a status other than 401. Retry over
   victim × operator × value, up to `MAX_STATEFUL_TRIPLE_ATTEMPTS`.
5. **Operator restore**: when every operator is refused while the victim's source succeeded, the victim's
   credential calls the transition upward on the operator (restorer = victim, target = operator), then the triple
   is retried; one restore per operator, at most `MAX_PRIVILEGE_RESTORES = 3` per transition candidate. Every role
   field gets one upward value: the enum value with the lowest `valueScore(low) − valueScore(high)` below zero, bool
   `true`, number `0` (hand-written); a string or an enum with no such value gets none. With no value for any field
   the builder logs `restore unavailable` and moves on. Repairs a lost authorization, never a deleted account.
6. **C4 re-login probe** (`reLoginProbeConfirmsPrivilegeRemoved`): only when the follow-up is 2xx; the victim logs
   in again and replays its slice. Every call before the source must end in the same status group as in the triple
   (`callsBeforeSourceMatchTriple`). The fault is kept when the source itself gets 403 and the same slice with the
   source sent without credentials gets a status other than 403; otherwise it is UNCONFIRMED.

Log lines: `Assembled … statuses A/B/C`, `Discarded a VOID … codes A/B/C`, `Discarded an UNCONFIRMED …`, and
`… proven by an attempt with statuses A/B/C` once per transition op (count triples from `Assembled` only). The
builder's diagnostics are `debug`; EvoMaster ships `<root level="warn">`.

## 4. Fault codes in reports

- F100–F104: HTTP faults (F100 = 500, F101 = response does not match schema, F103 = delete not working).
- F200–F210: security faults, the Şahin oracles, from `DefinedFaultCategory` (`com.webfuzzing:commons:0.6.0`):

| | | | | |
|---|---|---|---|---|
| 200 SQL_INJECTION | 201 XSS | 202 SSRF | 203 MASS_ASSIGNMENT | 204 SECURITY_EXISTENCE_LEAKAGE |
| 205 NOT_RECOGNIZED_AUTHENTICATED | 206 WRONG_AUTHORIZATION | 207 IGNORE_ANONYMOUS | 208 ANONYMOUS_MODIFICATIONS | 209 LEAKED_STACK_TRACES |
| 210 HIDDEN_ACCESSIBLE_ENDPOINT | | | | |

- 970: ours, experimental, needs `--useExperimentalOracles true`.
- Each test carries an H-code (HTTP status) and an F-code (fault type).
