# 0037 — A home's place: a ward or a town, picked from the cloud's search

- **Status:** Proposed, 2027-01-01. The coordinator's brief of 2027-01-01 sets decisions 1, 2, 7 and 8, and what the home keeps (decision 3); the rest is delegated.
- **Date:** 2027-01-01
- **Amends:** [ADR-0005](0005-homes.md), decision 3: beside its time zone and its languages, a home may have a place.

## Context

- **The weather needs a place,** and the cloud knows none: a home has a name, a time zone and languages. `Asia/Ho_Chi_Minh` covers the whole of Vietnam.
- **A ward's centre is enough.** The global models that cover Vietnam have a grid of 9 to 45 km ([Open-Meteo](https://open-meteo.com/en/docs), and its [air quality](https://open-meteo.com/en/docs/air-quality-api)), and a street or a phone's position would say more than the answer needs.
- **How others set it:**

  | Product | The home's place | Who sets it, and without one |
  |---|---|---|
  | Google Home | A typed address for each home, "used as the default location unless you specify another place". "You can edit or delete this address anytime" | Not stated |
  | Alexa | A typed address for each device. A skill gets the full address, or only the country and the postal code | A skill without it asks, or does less |
  | Home Assistant | A point on a map, with the country, the time zone and the elevation as fields of their own | Administrators only |

- **Vietnam's places change.** Since 1 July 2025 it has 34 provinces and cities and 3,321 wards, communes and special zones, with no districts, and Bắc Ninh became a city on 20 September 2026. People still say the former names: a person of Trúc Bạch now lives in Phường Ba Đình.
- **A search that others offer does not serve.** Open-Meteo's geocoder, tried on 2027-01-01, finds "Quận Ba Đình", which is no more, and nothing for "Phường Ba Đình" or "Nhiêu Lộc". Nominatim's public service forbids autocomplete.
- **Identifiers age.** Google's place IDs "may change over time", and one that is obsolete gets `NOT_FOUND`: whoever keeps it has to search again.

## Decision

1. **A home's place is a ward, a commune or a town, which a person picks by name,** never the position of a phone or a device. It is optional: a home without one works as before.
2. **The cloud answers the search itself,** `POST /app/v1/places:search`, from its own list: by present and former names, with or without accents, and with the region, the former district or the former province beside them. Anyone signed in may search, since a home that is being created is not there yet to ask about. The query goes in the body, since it says where somebody lives. Nobody keeps it, and nobody logs it, a search's answer or a home's place.
3. **The home keeps the place's `id`, its name, its region, its country, and its centre to 2 decimals** of a degree, about 1 km. The app sends only the `id`. The API gives the `id`, the name, the region and the country, and not the centre, which no app needs and which the `id` decides.
4. **The owner sets it, and everyone in the home sees it,** as its name, time zone and languages ([ADR-0028](0028-a-home-without-admins.md), decision 2). Someone with only an invitation's code does not see it.
5. **The home's place follows the official changes by itself.** It is read under its present name; a place merged into another becomes that other; one that is divided, or goes with nothing in its stead, stays as it last was until the owner picks again, since the home has not moved. Only setting a place that the cloud does not have fails, with `409` `unknown_place`.
6. **The time zone stays apart.** Neither sets the other: a change of place that moved the time zone would move the home's reminders with it, unseen ([ADR-0004](0004-conventions.md)). Home Assistant keeps the two as separate fields too.
7. **No device gets it, and it goes with the home.** The weather comes as the assistant's answer. Deleting the home deletes it. An AI model gets the ward's and the region's name only in the answer of a weather call, so only when somebody asks: never in its standing instructions, and never the `id` or the centre, since only what the answer needs leaves our cloud.
8. **Whoever shows or says a forecast names its source,** in the app and on a device, in words or on the screen. **We make no warning of our own** of a storm, a flood or other danger from a model's figures: the Law on Hydrometeorology takes a licence to forecast or to warn (articles 8(7) and 25(1)), and Decree 219/2026 fines relaying a bulletin without its source, or with its content changed. Which service the forecast comes from is the cloud's to choose, and no part of the protocol. Whether relaying a foreign model's forecast takes a licence is not settled: a lawyer answers that before anything is sold.
9. **Without a place, the assistant guesses none.** It says that it does not know where the home is, that the owner can choose a place in the app, and that the person can name one; a place named in the question is answered in any case.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The phone's position | It asks for a permission, is finer than any forecast, and is the phone's, not the home's |
| A typed street address, as Google Home and Alexa | More than the weather needs, and it has to be turned into a place by a service that knows Vietnam's present wards |
| A point on a map, as Home Assistant | Precise by nature, and harder for a person who knows the ward's name |
| The app searches a service of others itself | The ones read miss today's wards, or forbid it, and it would tell them who asks from where |
| The list shipped in the app | 3,321 wards, their former names, and the towns abroad, out of date at each change until the app is updated |
| `GET …?query=` | URLs are logged (RFC 9110, §17.9) |
| The centre in the API too | No side would read it, and it is a number that two engines round differently |
| The name alone kept | "Ba Đình" is a ward in Hà Nội and a commune in Thanh Hoá, and names change |
| An error when a home's place has been merged | Each merger would take the weather from homes that did nothing |
| The place sets the time zone, or offers to | One time zone for all of Vietnam, and the phone's is right when the home is created. An offer can come in a later minor, with the place's time zone in the search |
| A member may set it | The home itself is the owner's to change (ADR-0028) |

## Consequences

- Positive:
  - "what is the weather like?" has an answer without naming a place each time;
  - a ward's name is all that the home says of where it is;
  - a merger or a new name asks nothing of anyone.
- Negative / accepted trade-offs:
  - the cloud keeps a list of places, with the former names and what became of each, and updates it at every official change. The database that the examples' names come from has each present unit with the former ones that it was made from ([`bando_co_dvch.sql`](https://github.com/thanglequoc/vietnamese-provinces-database/blob/master/dataset-generation-scripts/bando_co_dvch.sql), `truocsapnhap`), by name and without their codes, from [the state's map publisher](https://sapnhap.bando.com.vn), whose terms are not checked: ai-cloud checks them before it uses it. Without it, the mapping comes from the lists of before July 2025 and the resolutions;
  - in a large commune, the forecast is that of its centre.
- Follow-up:
  - **here:** the app API 1.25, with this ADR;
  - **ai-cloud:** the list and its search, `place_id` and `place`, `place_search_rate`, and the weather, with its source;
  - **ai-app:** the search when a home is created and in the home's settings, the place shown to everyone in the home, and the forecast's source where one is shown.

## References

Read 2027-01-01:
- Google: [home address](https://support.google.com/googlehome/answer/7551002?hl=en); [Autocomplete](https://developers.google.com/maps/documentation/places/web-service/place-autocomplete), a `POST` with at most five predictions, and [place IDs](https://developers.google.com/maps/documentation/places/web-service/place-id).
- Amazon: [a device's address](https://developer.amazon.com/en-GB/docs/alexa/custom-skills/use-device-address.html).
- Home Assistant: [basic information](https://www.home-assistant.io/docs/configuration/basic/), and [`config/core.py`](https://github.com/home-assistant/core/blob/dev/homeassistant/components/config/core.py), whose `config/core/update` has `require_admin`.
- Vietnam's units: [Decision 19/2025/QĐ-TTg](https://xaydungchinhsach.chinhphu.vn/bang-danh-muc-va-ma-so-cua-34-tinh-thanh-moi-cac-don-vi-hanh-chinh-cap-xa-moi-11925070418263625.htm), [Resolution 39/2026/QH16](https://xaydungchinhsach.chinhphu.vn/toan-van-nghi-quyet-so-39-2026-qh16-thanh-lap-thanh-pho-bac-ninh-tu-20-9-2026-11926090308214813.htm) on Bắc Ninh, and [vietnamese-provinces-database](https://github.com/thanglequoc/vietnamese-provinces-database) (MIT), from which the examples' names and codes come.
- Searches of others: [Open-Meteo's geocoding](https://open-meteo.com/en/docs/geocoding-api), and [Nominatim's usage policy](https://operations.osmfoundation.org/policies/nominatim/).
- Law: [Law on Hydrometeorology, consolidated, 167/VBHN-VPQH](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/10/167-vbhn-vpqh.signed.pdf), and [Decree 219/2026/NĐ-CP](https://xaydungchinhsach.chinhphu.vn/nghi-dinh-so-219-2026-nd-cp-quy-dinh-ve-xu-phat-vi-pham-hanh-chinh-trong-linh-vuc-khi-tuong-thuy-van-119260812151802231.htm), in force since 8 August 2026.
- [RFC 7396](https://www.rfc-editor.org/rfc/rfc7396) (JSON merge patch), and [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110), §17.9.
