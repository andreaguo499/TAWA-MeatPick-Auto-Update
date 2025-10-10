# %% [markdown]
# # Data Analysis with Cursor
# This section explores random data generation.

# %%
import numpy as np
data = np.random.rand(5)
print("Random data:", data)

# %% [markdown]
# ## Results
# The output shows a 5-element array of random numbers.

# %%
# Additional analysis example
import matplotlib.pyplot as plt

# Generate more data for visualization
x = np.linspace(0, 10, 100)
y = np.sin(x) + np.random.normal(0, 0.1, 100)

# %% [markdown]
# ## Visualization
# Let's create a simple plot to visualize our data.

# %%
plt.figure(figsize=(10, 6))
plt.plot(x, y, 'b-', alpha=0.7, label='Noisy sine wave')
plt.xlabel('X values')
plt.ylabel('Y values')
plt.title('Sample Data Visualization')
plt.legend()
plt.grid(True)
plt.show()

# %% [markdown]
# ## Summary Statistics
# Calculate some basic statistics for our data.

# %%
print(f"Mean: {np.mean(y):.3f}")
print(f"Standard deviation: {np.std(y):.3f}")
print(f"Min value: {np.min(y):.3f}")
print(f"Max value: {np.max(y):.3f}")

# %% [markdown]
# ## Conclusion
# This analysis demonstrates how to structure Python code with Jupyter-style cells in Cursor.
# Each cell can contain either code or markdown documentation.
