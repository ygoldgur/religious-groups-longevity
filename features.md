# Feature Definitions — Religious Groups Dataset

38 columns total. Identifiers (3), core feature blocks (32), derived (3).
All features are 1–10 ordinal unless noted. Higher = more of the named property.

## Identifier columns
| Col | Meaning |
|---|---|
| `Group` | Group name |
| `Longevity_Years` | Years existed (for extinct) or years extant so far (for extant) |
| `Status` | `Extant` or `Extinct` |

## I. Core Identity (7)
| Code | Name | Meaning |
|---|---|---|
| `Econ` | Economic Resources | Material wealth at the membership level (not institutional treasury) |
| `Land` | Territorial Attachment | Degree to which group identity depends on a specific physical territory |
| `Auth` | Religious Authority | How strong is the formal religious-doctrinal authority structure |
| `Lead` | Charismatic Leadership | How dependent the group is on a charismatic founder/leader |
| `Pop` | Population Size | At peak (extinct) or current (extant) |
| `R/M` | Rational/Mystical Balance | 1 = mystical/experiential, 10 = rational/textual |
| `Ext` | External Antagonism | How much the broader society opposes the group |

## II. Sociological (7)
| Code | Name | Meaning |
|---|---|---|
| `S1` | Demographic Pressure | Fertility/birth rate relative to surrounding population |
| `S2` | Doctrinal Stability | How stable the group's core teachings are over time |
| `S3` | Theological Rigidity | Tolerance for doctrinal variation |
| `RF` | Ritual Frequency | Frequency/density of obligatory religious practice (renamed from S4) |
| `S5` | Political Agency | Ability to organize collective political action |
| `S6` | Sociological Autonomy | Internal self-governance vs. dependence on outside institutions |
| `S7` | Hierarchical Structure | Formal organizational hierarchy depth |

## III. Survival Dynamics (6)
| Code | Name | Meaning |
|---|---|---|
| `D` | Decay | Rate of internal decline at observation point |
| `P` | Persistence Pressure | Active forces sustaining the group |
| `H` | Hardship | Internal/external suffering imposed |
| `Ret` | Retention | Ability to keep members generationally |
| `Elas` | Boundary Flexibility | How permeable group boundaries are to outsiders |
| `BD` | Boundary Definition | Sharpness of "in" vs. "out" identity markers |

## IV. Stark/Iannaccone/Sosis (5 NEW)

Drawn from Stark (1996) "Why Religious Movements Succeed or Fail",
Iannaccone (1994) "Why Strict Churches Are Strong", and
Sosis & Bressler (2003) "Cooperation and Commune Longevity".

| Code | Name | Meaning | Anchors |
|---|---|---|---|
| `SC` | Strictness Cost | Composite lifestyle demands beyond mainstream (dress, diet, time, sex, money) | 1=Reform Judaism / UU; 4=Modern Orthodox; 7=Mormons / Lubavitch; 10=Amish / Haredi-kollel |
| `CC` | Cultural Continuity | How much the group retains its surrounding tradition's vocabulary, scriptures, practices | 1=Cult of Isis in Greco-Roman / OTO in Christian Europe; 4=Mormons / Sabbateans; 7=Lutheranism / Hasidism; 10=Reform Judaism / Vatican II Catholics |
| `SM` | Stigma Markers | Visibility of membership to outsiders (dress, hair, public conduct) | 1=Reform Jews / UU / secular humanists; 4=Sikh turban / Modern Orthodox kippah; 7=Wahhabi thawb / monastic robes; 10=Amish plain dress / Hare Krishna saffron / shtreimel |
| `RA` | Ritual Arousal | Emotional/sensory intensity of rituals (Whitehouse's "modes of religiosity") | 1=Quaker silent meeting / Reform service; 4=Sunday Mass / Shabbat dinner; 7=Pentecostal worship / Sufi dhikr; 10=Whirling Dervish sema / speaking in tongues / Khlysty radenie |
| `EN` | External Network Openness | Member's actual social ties to non-members (distinct from `Elas` admission policy) | 1=Amish / Hutterites / Satmar; 4=Lubavitch outreach / Mormons in mixed workplace; 7=Modern Orthodox / mainstream Catholics; 10=Reform Jews / Episcopalians / secular humanists |

## V. Group-Context (3 NEW)

Capture relationship to parent religious tradition and capacity for organized force.

| Code | Name | Meaning | Anchors |
|---|---|---|---|
| `PS` | Parent Share | Group's rough population share within its parent religious tradition (current for extant, peak for extinct) | 1=<1% niche (Karaites, Druze-vs-Muslims, Plymouth Brethren); 4=~5% (Reform vs. world Jewry); 7=~20-30% (Pentecostalism in Christianity, Reform in US Jews); 10=>50% dominant (Catholicism, Sunni, Rabbinic Judaism today) |
| `AC` | Armed Capacity | Extent of organized armed force tied to group identity | 1=pacifist (Quakers, Amish, Jains); 4=defensive militia only (Yazidi YBS, Hasidic shomrim); 7=distinct armed wing (Druze, Sikh Khalsa, Maronites); 10=state military or warrior caste (Wahhabism / Saudi state, Hezbollah, Sikh Empire, Early Mormons / Nauvoo Legion) |
| `PT` | Parent Tension | Tension specifically with the parent religious tradition (distinct from `Ext`, which is broader society) | 1=fully accepted (Catholic Jesuits in Catholicism); 4=tolerated but unusual (Reform Judaism today, Pentecostalism in Protestantism); 7=significant tension (Hasidim vs. Mitnagdim 18thc, Karaites vs. Rabbanites); 10=heretical / excommunicated (Cathars, Sabbateans, Baha'i, Jewish Christians) |

## VI. Persistence Mechanics (4 NEW round 2)

Added after first round of diagnostics showed ancient diasporic-Jewish groups
were systematically under-predicted. These features capture the structural
conditions that let small groups persist for millennia.

| Code | Name | Meaning | Anchors |
|---|---|---|---|
| `EnD` | Endogamy strictness | Rough % of marriages within group | 1=Episcopalians (~30%); 4=Reform Jews (~50%); 7=Modern Orthodox (~90%); 10=Samaritans / Druze / Haredi / Amish / Hutterites (>98%) |
| `Disp` | Geographic dispersion | Number of major population centers (single-center groups die on one shock; dispersed groups can lose 90% of centers and survive) | 1=single town (Samaritans = Nablus); 4=single country/region (Druze, Yazidis); 7=multi-continental, dozens of centers (Mormons, Orthodox Jewry); 10=global ubiquity (Catholics, Sunni, Pure Land in East Asia) |
| `Lang` | Distinct community language | Daily-use community register vs. ceremonial-only | 1=no distinct (UU, Reform Jews); 4=ceremonial-only (Latin post-Vatican II); 7=living liturgical+community (Modern Orthodox Hebrew); 10=full daily community language (Hasidic Yiddish, Druze Arabic dialect, Theravada Pali study) |
| `Endow` | Institutional endowment | Wealth beyond member-level (treasuries, properties, waqf) | 1=no central wealth (most NRMs); 4=local property; 7=major denominational endowment (UMC, JW Watchtower); 10=state-treasury level (Vatican, LDS \$150B+, Wahhabi-Saudi oil wealth) |

## VII. Derived Metrics (3)
| Code | Formula | Interpretation |
|---|---|---|
| `Rupture_Score` | `(D * H) / max(P, 1)` | Risk score; high = unstable |
| `Persistence_Index` | `(Ret + Elas) * RF` | Practice-anchored stickiness |
| `Actual_Growth` | `(S2 * Ret) / 10` | Stable transmission proxy |

## Schema notes
- `S4` was renamed `RF` for clarity (frequency vs. arousal split). No data change.
- All scoring of new features is first-pass; intended for refinement.
- Round 1 (8 features) added +0.130 to ridge CV R² (0.183 → 0.313).
- Round 2 (4 features) added +0.054 (0.313 → 0.367).
- 6 theory-grounded interactions added +0.030 (0.367 → 0.397).
- Cox PH on full 32 features achieves cross-validated c-index = 0.801.

## Modeling approach
- **For ranking / k-NN** on the full extant+extinct set: use the 32-feature ridge
  or LASSO model on log(Longevity_Years).
- **For predicting survival of extant groups**: use Cox PH (`cox_ph.py`). It treats
  extant groups as right-censored, not as failures, which is the correct setup.
- **Interaction terms** (Phase 1 / Test 2c): `SC²`, `Lead²`, `AC × Ext`, `Land × S6`,
  `S1 × Ret`, `EN × BD`. Confirm Iannaccone (inverted-U strictness), Weber
  (inverted-U charisma), and the fertility×retention coupling.
