# Page Override: App Shell

Overrides MASTER for the signed-in HotelOps shell.

## Typography override
- Heading: Calistoga (from MASTER)
- Body: Source Sans 3 (override Inter — project rule avoids Inter)

## Layout
- Dense dashboard (density 8): left sidebar primary nav, groups ≤5 items each
- Sticky header with property switcher; content has padding-top compensation
- No overflow-hidden on nav — wrap/scroll nav groups

## Interaction
- Focus ring: 2px solid `--color-ring`, offset 2px
- Touch targets ≥ 44×44px for nav and primary CTAs
- Prefers-reduced-motion: disable transform hover lifts
