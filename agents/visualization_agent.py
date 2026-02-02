import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import os
import time

class VisualizationAgent:
    def __init__(self, static_folder):
         # Save plots in 'static/plots' folder
         self.plot_dir = os.path.join(static_folder, 'plots')
         os.makedirs(self.plot_dir, exist_ok=True)

    def generate_plot(self, df, intent):
        """
        Generates a plot based on the dataframe and intent.
        Returns: 
            Plot filename (e.g. 'plot_123.png') or None if failed.
        """
        try:
            if df is None or df.empty or len(df) < 1:
                return None

            plt.figure(figsize=(10, 6))
            sns.set_theme(style="darkgrid")
            
            # Simple Logic: Only plot if we have at least 1 numeric column
            numeric_cols = df.select_dtypes(include=['number', 'float', 'int']).columns.tolist()
            if not numeric_cols:
                 return None 

            # Identify X and Y
            # If aggregation (small result), index often has labels
            # If time series, need date column
            
            x_col = None
            y_col = numeric_cols[0] # Aggregation/Metric is Y
            
            # Look for suitable X axis
            cat_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
            date_cols = [c for c in df.columns if any(k in c.lower() for k in ['date', 'time', 'year', 'month', 'day'])]
            
            plot_type = intent.get("plot_type", "auto")
            title = f"{y_col} Overview"

            if date_cols:
                x_col = date_cols[0]
                df.sort_values(by=x_col, inplace=True)
                if plot_type == 'auto': plot_type = 'line'
                title = f"{y_col} Trend over Time"
            elif cat_cols:
                x_col = cat_cols[0]
                if plot_type == 'auto': plot_type = 'bar'
                title = f"{y_col} by {x_col}"
            else:
                 # Provide fallback if only numbers
                 x_col = df.index
                 if plot_type == 'auto': plot_type = 'bar'

            # --- PLOTTING LOGIC ---
            if plot_type == 'line':
                sns.lineplot(data=df, x=x_col, y=y_col, marker='o')
                plt.xticks(rotation=45)
            elif plot_type == 'bar':
                if len(df) > 15: # Too many bars? perform horizontal bar
                    sns.barplot(data=df, x=y_col, y=x_col, orient='h')
                else:
                    sns.barplot(data=df, x=x_col, y=y_col)
                    plt.xticks(rotation=45)
            elif plot_type == 'scatter':
                if len(numeric_cols) > 1:
                     sns.scatterplot(data=df, x=numeric_cols[0], y=numeric_cols[1])
                     title = f"{numeric_cols[1]} vs {numeric_cols[0]}"
                else:
                     sns.stripplot(data=df, x=x_col, y=y_col)
            elif plot_type == 'pie':
                 # Use Matplotlib pie
                 plt.pie(df[y_col], labels=df[x_col], autopct='%1.1f%%', startangle=140)
            else:
                # Default
                sns.barplot(data=df, x=x_col, y=y_col)
                plt.xticks(rotation=45)

            plt.title(title)
            plt.tight_layout()
            
            # Save File
            filename = f"plot_{int(time.time())}.png"
            filepath = os.path.join(self.plot_dir, filename)
            print(f"DEBUG: Saving plot to {filepath}")
            plt.savefig(filepath)
            plt.close()
            
            return filename

        except Exception as e:
            print(f"Visualization Error: {e}")
            plt.close()
            return None
