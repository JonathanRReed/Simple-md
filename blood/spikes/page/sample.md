# A night at the pier

At **low tide** the *east* lamp blinked ~~twice~~ once. We set `gain` to 4 and checked the [tide chart](https://example.org/tides). 🌙 月明かり

## Field notes

- East pier
  - Take a reading at each post.
  - Check the rope.

1. Record the time.
2. Compare the two gauges.

- [x] Clean the lens
- [ ] Replace the battery

> The water reached the last rung.

> [!NOTE]
> Times below are local.

| Station | Exposure | First reading | Last reading | Depth (cm) | Battery | Sensor serial number |
| :--- | :---: | :---: | :---: | ---: | ---: | :--- |
| East pier | Open | 21:04 | 22:16 | 124 | 89% | EP-2026-049181 |
| Slip 2 | Sheltered | 21:17 | 22:23 | 98 | 61% | SP-2026-054221 |

### Readings

```typescript
const depth = (cm: number) => cm / 100;
console.log(depth(124));
```

```python
def label(post):
    return f"Pier {post}"
```

The mean depth is $\bar{x}$. Keep the original pairs.[^1]

$$
\bar{x} = \frac{1}{n}\sum_{i=1}^{n} x_i \qquad
A = \begin{pmatrix}1 & 2 \\ 3 & 4\end{pmatrix} \qquad r = \sqrt{x^2+y^2}
$$

#### Relay log

```mermaid
flowchart LR
    A[Gauge] --> B[Relay] --> C[Log]
```

```mermaid
sequenceDiagram
    Pier->>Shore: Depth
    Shore-->>Pier: Received
```

![Moonrise](moon.png) ![Wave heights](wave.svg)

[^1]: Both gauges use the same datum.
