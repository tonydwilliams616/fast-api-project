from sklearn.datasets import load_iris


iris = load_iris()

print(f"feature names: {iris.feature_names}")
print(f"target names: {iris.target_names}")
print(f"data shape: {iris.data.shape}")


# print(type(iris))
# print(dir(iris))
# # help(load_iris)
# print(data.keys)
# print(iris.keys())
