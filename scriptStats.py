from sqlalchemy import create_engine, exc, text
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns


# Remplacer par vos infos de connexion
engine = create_engine("postgresql://doledemaze:achanger@londres/dbdoledemaze")


try:
    co = engine.connect()

    co.execute(text("""
        SELECT 
            EXTRACT(YEAR FROM EventDate) AS Year,
            ReportStatus,
            COUNT(*) AS EventCount
        FROM Event
        GROUP BY Year, ReportStatus
        ORDER BY Year, ReportStatus;

        SELECT 
            Model,
            COUNT(*) AS InvolvementCount
        FROM Aircraft
        JOIN Event USING (RegistrationNumber)
        GROUP BY Model
        ORDER BY InvolvementCount DESC;

        SELECT 
            a.AirportCode,
            a.AirportName,
            a.Country,
            a.Latitude,
            a.Longitude,
            COUNT(e.EventId) AS EventCount
        FROM Event e
        JOIN Airport a ON e.AirportCode = a.AirportCode
        GROUP BY a.AirportCode, a.AirportName, a.Country, a.Latitude, a.Longitude
        ORDER BY EventCount DESC;

        SELECT 
            PhaseOfFlight,
            COUNT(*) AS EventCount
        FROM Flight
        JOIN Event USING (FlightId)
        GROUP BY PhaseOfFlight
        ORDER BY EventCount DESC;


        SELECT 
            WeatherCondition,
            COUNT(*) AS EventCount
        FROM Weather
        JOIN Event USING (EventId)
        GROUP BY WeatherCondition
        ORDER BY EventCount DESC;


        SELECT 
            w.WeatherCondition,
            i.InjurySeverity,
            COUNT(*) AS Count
        FROM Injuries i
        JOIN Weather w ON i.EventId = w.EventId
        GROUP BY w.WeatherCondition, i.InjurySeverity
        ORDER BY Count DESC;


    """))

    # Requête pour analyser les corrélations
    query = """
    WITH FacteursContributifs AS (
        SELECT 
            e.EventId,
            w.WeatherCondition,
            a.AircraftDamage,
            f.PhaseOfFlight,
            i.InjurySeverity,
            i.FatalInjuries,
            i.SeriousInjuries,
            i.MinorInjuries,
            i.Uninjured
        FROM Event e
        JOIN Weather w ON e.EventId = w.EventId
        JOIN Aircraft a ON e.RegistrationNumber = a.RegistrationNumber
        JOIN Flight f ON e.FlightId = f.FlightId
        JOIN Injuries i ON e.EventId = i.EventId
    )
    SELECT 
        WeatherCondition,
        AircraftDamage,
        PhaseOfFlight,
        InjurySeverity,
        COUNT(*) as NombreIncidents,
        SUM(FatalInjuries) as TotalFatalites,
        SUM(SeriousInjuries) as TotalBlessuresGraves,
        SUM(MinorInjuries) as TotalBlessuresLegeres,
        SUM(Uninjured) as TotalNonBlesses
    FROM FacteursContributifs
    GROUP BY WeatherCondition, AircraftDamage, PhaseOfFlight, InjurySeverity
    ORDER BY NombreIncidents DESC;
    """

    # Exécution de la requête et conversion en DataFrame
    df = pd.read_sql_query(query, engine)

    # Création de visualisations
    plt.figure(figsize=(15, 10))

    # 1. Graphique de la répartition des incidents par condition météo et gravité
    plt.subplot(2, 2, 1)
    weather_severity = df.groupby(['WeatherCondition', 'InjurySeverity'])['NombreIncidents'].sum().unstack()
    weather_severity.plot(kind='bar', stacked=True)
    plt.title('Répartition des incidents par condition météo et gravité')
    plt.xticks(rotation=45)
    plt.legend(title='Gravité')

    # 2. Graphique de la répartition des incidents par phase de vol et gravité
    plt.subplot(2, 2, 2)
    phase_severity = df.groupby(['PhaseOfFlight', 'InjurySeverity'])['NombreIncidents'].sum().unstack()
    phase_severity.plot(kind='bar', stacked=True)
    plt.title('Répartition des incidents par phase de vol et gravité')
    plt.xticks(rotation=45)
    plt.legend(title='Gravité')

    # 3. Graphique de la répartition des incidents par dommage d'aéronef et gravité
    plt.subplot(2, 2, 3)
    damage_severity = df.groupby(['AircraftDamage', 'InjurySeverity'])['NombreIncidents'].sum().unstack()
    damage_severity.plot(kind='bar', stacked=True)
    plt.title('Répartition des incidents par dommage d\'aéronef et gravité')
    plt.xticks(rotation=45)
    plt.legend(title='Gravité')

    # 4. Heatmap des corrélations entre facteurs
    plt.subplot(2, 2, 4)
    correlation_data = df[['NombreIncidents', 'TotalFatalites', 'TotalBlessuresGraves', 'TotalBlessuresLegeres', 'TotalNonBlesses']]
    sns.heatmap(correlation_data.corr(), annot=True, cmap='coolwarm')
    plt.title('Corrélations entre les différents types de blessures')

    plt.tight_layout()
    plt.show()

    # Affichage des statistiques descriptives
    print("\nStatistiques descriptives des incidents :")
    print(df.describe())

    # Affichage des résultats les plus significatifs
    print("\nTop 10 des combinaisons de facteurs les plus fréquentes :")
    print(df.nlargest(10, 'NombreIncidents')[['WeatherCondition', 'AircraftDamage', 'PhaseOfFlight', 'InjurySeverity', 'NombreIncidents']])

    # 1. Analyse des modèles d'avions par type d'événement
    query_modeles = """
    SELECT 
        a.Model,
        a.Make,
        e.ReportStatus,
        COUNT(*) as NombreEvenements
    FROM Event e
    JOIN Aircraft a ON e.RegistrationNumber = a.RegistrationNumber
    GROUP BY a.Model, a.Make, e.ReportStatus
    ORDER BY NombreEvenements DESC;
    """

    # 2. Analyse des moyennes de blessures par type d'événement
    query_blessures = """
    SELECT 
        e.ReportStatus,
        AVG(i.FatalInjuries) as MoyenneFatalites,
        AVG(i.SeriousInjuries) as MoyenneBlessuresGraves,
        AVG(i.MinorInjuries) as MoyenneBlessuresLegeres,
        AVG(i.Uninjured) as MoyenneNonBlesses
    FROM Event e
    JOIN Injuries i ON e.EventId = i.EventId
    GROUP BY e.ReportStatus;
    """

    # 3. Distribution des accidents par constructeur
    query_constructeurs = """
    SELECT 
        a.Make as Constructeur,
        COUNT(*) as NombreAccidents,
        COUNT(DISTINCT a.Model) as NombreModeles
    FROM Event e
    JOIN Aircraft a ON e.RegistrationNumber = a.RegistrationNumber
    GROUP BY a.Make
    ORDER BY NombreAccidents DESC;
    """

    # Exécution des requêtes
    df_modeles = pd.read_sql_query(query_modeles, engine)
    df_blessures = pd.read_sql_query(query_blessures, engine)
    df_constructeurs = pd.read_sql_query(query_constructeurs, engine)

    # Création des visualisations
    plt.figure(figsize=(20, 15))

    # 1. Graphique des modèles d'avions par type d'événement
    plt.subplot(2, 2, 1)
    top_modeles = df_modeles.groupby('Model')['NombreEvenements'].sum().nlargest(10)
    sns.barplot(x=top_modeles.index, y=top_modeles.values)
    plt.title('Top 10 des modèles d\'avions les plus impliqués')
    plt.xticks(rotation=45, ha='right')
    plt.ylabel('Nombre d\'événements')

    # 2. Graphique des moyennes de blessures
    plt.subplot(2, 2, 2)
    df_blessures_melted = pd.melt(df_blessures, 
                                 id_vars=['ReportStatus'],
                                 value_vars=['MoyenneFatalites', 'MoyenneBlessuresGraves', 
                                           'MoyenneBlessuresLegeres', 'MoyenneNonBlesses'],
                                 var_name='Type de Blessure',
                                 value_name='Moyenne')
    sns.barplot(data=df_blessures_melted, x='ReportStatus', y='Moyenne', hue='Type de Blessure')
    plt.title('Moyenne des blessures par type d\'événement')
    plt.xticks(rotation=45, ha='right')
    plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')

    # 3. Graphique des constructeurs
    plt.subplot(2, 2, 3)
    top_constructeurs = df_constructeurs.head(10)
    sns.barplot(data=top_constructeurs, x='Constructeur', y='NombreAccidents')
    plt.title('Top 10 des constructeurs par nombre d\'accidents')
    plt.xticks(rotation=45, ha='right')
    plt.ylabel('Nombre d\'accidents')

    # 4. Heatmap des corrélations entre types d'événements et blessures
    plt.subplot(2, 2, 4)
    correlation_data = df_blessures.set_index('ReportStatus')
    sns.heatmap(correlation_data.corr(), annot=True, cmap='coolwarm')
    plt.title('Corrélations entre types de blessures')

    plt.tight_layout()
    plt.show()

    # Affichage des statistiques détaillées
    print("\nTop 10 des modèles d'avions les plus impliqués :")
    print(df_modeles.groupby(['Model', 'Make'])['NombreEvenements'].sum().nlargest(10))

    print("\nMoyennes des blessures par type d'événement :")
    print(df_blessures)

    print("\nTop 10 des constructeurs :")
    print(df_constructeurs.head(10))

except exc.SQLAlchemyError as e:
    print("Erreur SQLAlchemy:", e)
finally:
    if co:
        co.close()

# Lecture des données avec Pandas
query = "SELECT * FROM ta_table"
df = pd.read_sql_query(query, engine)

# ➤ Graphique en ligne
df.plot(x="colonne_x", y="colonne_y", kind="line")
plt.title("Graphique en ligne")
plt.show()

# ➤ Graphique en barres
df.plot(x="colonne_x", y="colonne_y", kind="bar")
plt.title("Graphique en barres")
plt.show()

# ➤ Histogramme
df["colonne"].plot(kind="hist", bins=10)
plt.title("Histogramme")
plt.show()

# ➤ Camembert
df["colonne"].value_counts().plot(kind="pie", autopct="%1.1f%%")
plt.title("Camembert")
plt.ylabel("")  # pour enlever l'étiquette par défaut
plt.show()

# ➤ Nuage de points
df.plot(kind="scatter", x="colonne_x", y="colonne_y")
plt.title("Nuage de points")
plt.show()