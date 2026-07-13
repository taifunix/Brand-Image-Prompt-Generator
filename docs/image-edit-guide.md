# Image Edit Guide

`compile-edit` is intentionally separate from concept compilation. Give it the
source image, requested local changes and every frozen domain:

```powershell
nvc compile-edit --source-image generated.png --change "reduce cyan glow" --preserve composition --preserve characters --output output/edit-packet.json
```

If requested text mentions a frozen domain (composition, characters, text,
background or project assets), compilation stops. A rebuild must be explicitly
requested in a later workflow rather than hidden inside a local edit.
