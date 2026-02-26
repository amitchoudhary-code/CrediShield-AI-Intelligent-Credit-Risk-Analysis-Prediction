# show_features.py
import joblib
import traceback

MODEL_PATH = "best_model.pkl"

def find_feature_names(model):
    try:
        if hasattr(model, "feature_name_"):
            return list(model.feature_name_)
        if hasattr(model, "feature_name"):
            fn = model.feature_name
            return list(fn) if fn is not None else None

        if hasattr(model, "booster_") and hasattr(model.booster_, "feature_name"):
            return list(model.booster_.feature_name())

        if hasattr(model, "get_booster"):
            try:
                b = model.get_booster()
                if hasattr(b, "feature_name"):
                    return list(b.feature_name())
            except Exception:
                pass

        if hasattr(model, "booster") and callable(getattr(model, "booster")):
            try:
                b = model.booster()
                if hasattr(b, "feature_name"):
                    return list(b.feature_name())
            except Exception:
                pass
    except:
        pass
    return None

def main():
    try:
        m = joblib.load(MODEL_PATH)
    except Exception as e:
        print("ERROR_LOADING_MODEL:", e)
        traceback.print_exc()
        return

    names = find_feature_names(m)
    if names:
        print("FEATURE_NAMES_LIST:")
        print(",".join(map(str, names)))
    else:
        print("NO_FEATURE_NAMES_FOUND")

if __name__ == "__main__":
    main()
