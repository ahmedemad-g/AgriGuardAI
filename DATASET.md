# Dataset

The AgriGuard AI leaf classifier was trained on images from **WheatDisease v1.0**.

- **Curated and published by:** KHAOS group (ITIS Software, University of Malaga), ISIDROS Open Data portal: https://khaos.uma.es/isidros-opendata/
- **Original images:** *Wheat Plant Diseases High Resolution Dataset*, Kushagra Verma (Kaggle, 2024): https://www.kaggle.com/datasets/kushagra3204/wheat-plant-diseases
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0): https://creativecommons.org/licenses/by/4.0/

The full package has 9,330 images in 21 classes. Its own `README.md` and `SOURCES.md` (included in the package) list every class and the original sources.

## What this project used

Only 5 of the classes:

| Class | Images |
|---|---:|
| yellow_rust | 1,299 |
| mildew | 989 |
| healthy | 886 |
| brown_rust | 772 |
| septoria | 337 |
| **Total** | **4,283** |

Split for training: 3,427 train / 428 validation / 428 test. For training the images are resized to 224 x 224.

## Where to get it

The package (about 1.7 GB) is not stored in the repository files because of its size. It is attached to the release [dataset-v1.0](https://github.com/ahmedemad-g/AgriGuardAI/releases/tag/dataset-v1.0) as `wheatdisease_v1.0.zip`. It is also available from the original sources linked above.

## Attribution

```bibtex
@dataset{verma2024wheatdiseases,
  author    = {Verma, Kushagra},
  title     = {Wheat Plant Diseases High Resolution Dataset},
  year      = {2024},
  publisher = {Kaggle},
  url       = {https://www.kaggle.com/datasets/kushagra3204/wheat-plant-diseases}
}
```

Curated version: WheatDisease v1.0, KHAOS group, University of Malaga (ISIDROS Open Data), CC BY 4.0.
