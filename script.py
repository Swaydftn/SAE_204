from sqlalchemy import create_engine, exc, text
import pandas as pd

engine = create_engine("postgresql://doledemaze:achanger@londres/dbdoledemaze")

try:
	co = engine.connect()

	df = pd.read_csv('~/BDD/semestre2/SAE204/archive/AviationData.csv', sep=',', encoding='latin1', low_memory=False)


	co.execute(text("DROP TABLE IF EXISTS Airport, Aircraft, Event, Flight, Injuries CASCADE;"))

	co.execute(text("""
		CREATE TABLE Airport (    
			AirportId SERIAL PRIMARY KEY,
			AirportCode VARCHAR(10) UNIQUE,
			AirportName VARCHAR(255)
		);
	"""))

	# Table Aircraft
	co.execute(text("""
		CREATE TABLE Aircraft (
			AircraftId SERIAL PRIMARY KEY,
			RegistrationNumber VARCHAR(50) UNIQUE,
			Make VARCHAR(100),
			Model VARCHAR(100),
			AmateurBuilt BOOLEAN,
			NumberOfEngines INT,
			EngineType VARCHAR(100),
			AircraftCategory VARCHAR(50),
			AircraftDamage VARCHAR(50)
		);
	"""))

	# Table Event
	co.execute(text("""
		CREATE TABLE Event (
			EventId VARCHAR(50) PRIMARY KEY,
			AccidentNumber VARCHAR(20),
			EventDate DATE,
			Location VARCHAR(255),
			Country VARCHAR(100),
			Latitude FLOAT,
			Longitude FLOAT,
			WeatherCondition VARCHAR(50),
			PhaseOfFlight VARCHAR(100),
			ReportStatus VARCHAR(100),
			PublicationDate DATE,
			AirportId INT REFERENCES Airport(AirportId),
			AircraftId INT REFERENCES Aircraft(AircraftId)
		);
	"""))

	# Table Flight
	co.execute(text("""
		CREATE TABLE Flight (
			FlightId SERIAL PRIMARY KEY,
			EventId VARCHAR(50) REFERENCES Event(EventId),
			PurposeOfFlight VARCHAR(100),
			FARDescription VARCHAR(100),
			Schedule VARCHAR(50),
			AirCarrier VARCHAR(100)
		);
	"""))

	# Table Injuries
	co.execute(text("""
		CREATE TABLE Injuries (
			InjuryId SERIAL PRIMARY KEY,
			EventId VARCHAR(50) REFERENCES Event(EventId),
			InjurySeverity VARCHAR(50),
			FatalInjuries INT,
			SeriousInjuries INT,
			MinorInjuries INT,
			Uninjured INT
		);
	"""))
	airport_df=df[['Airport.Code','Airport.Name']].dropna().drop_duplicates(subset=['Airport.Code'])
	airport_df.columns = ['AirportCode','AirportName']

	aircraft_df = df[['Registration.Number','Make','Model','Amateur.Built','Number.of.Engines','Engine.Type','Aircraft.Category','Aircraft.damage']].dropna().drop_duplicates(subset=['Registration.Number'])
	aircraft_df.columns = ['RegistrationNumber','Make','Model','AmateurBuilt','NumberOfEngines','EngineType','AircraftCategory','AircraftDamage']

	event_df = df[['Event.Id','Accident.Number','Event.Date','Location','Country','Latitude','Longitude','Weather.Condition','Broad.phase.of.flight','Report.Status','Publication.Date','Airport.Code','Registration.Number']].dropna().drop_duplicates(subset=['Event.Id'])
	event_df.columns = ['EventId','AccidentNumber','EventDate','Location','Country','Latitude','Longitude','WeatherCondition','PhaseOfFlight','ReportStatus','PublicationDate','AirportCode','RegistrationNumber']

	flight_df = df[['Event.Id','Purpose.of.flight','FAR.Description','Schedule','Air.carrier']].dropna()
	flight_df.columns = ['EventId','PurposeOfFlight','FARDescription','Schedule','AirCarrier']
	flight_df = flight_df[flight_df['EventId'].isin(event_df['EventId'])]
	flight_df= flight_df.drop_duplicates(subset=['EventId'])

	injuries_df = df[['Event.Id','Injury.Severity','Total.Fatal.Injuries','Total.Serious.Injuries','Total.Minor.Injuries','Total.Uninjured']].dropna()
	injuries_df.columns = ['EventId','InjurySeverity','FatalInjuries','SeriousInjuries','MinorInjuries','Uninjured']
	injuries_df = injuries_df[injuries_df['EventId'].isin(event_df['EventId'])]
	injuries_df = injuries_df.drop_duplicates(subset=['EventId'])

	# Pour convertir tous les NaN en chaîne "NULL" 
	airport_df_sql = airport_df.fillna('NULL')
	aircraft_df_sql = aircraft_df.fillna('NULL')
	event_df_sql = event_df.fillna('NULL')
	flight_df_sql = flight_df.fillna('NULL')
	injuries_df_sql = injuries_df.fillna('NULL')


	 # Insertion table Airport
	for row in airport_df_sql.itertuples():
		co.execute(text("""
			INSERT INTO Airport (AirportCode, AirportName) VALUES (:ac, :an)
		"""), {'ac': row.AirportCode, 'an': row.AirportName})

	# Insertion table Aircraft
	for row in aircraft_df_sql.itertuples():
		co.execute(text("""
			INSERT INTO Aircraft (RegistrationNumber, Make, Model, AmateurBuilt, NumberOfEngines, EngineType, AircraftCategory, AircraftDamage)
			VALUES (:reg, :mk, :mdl, :ab, :noe, :et, :ac, :ad)
		"""), {
			'reg': row.RegistrationNumber, 
			'mk': row.Make, 
			'mdl': row.Model, 
			'ab': row.AmateurBuilt, 
			'noe': row.NumberOfEngines, 
			'et': row.EngineType, 
			'ac': row.AircraftCategory, 
			'ad': row.AircraftDamage
		})

	# Insertion table Event
	for row in event_df_sql.itertuples():
		co.execute(text("""
			INSERT INTO Event (EventId, AccidentNumber, EventDate, Location, Country, Latitude, Longitude, WeatherCondition, PhaseOfFlight, ReportStatus, PublicationDate, AirportId, AircraftId)
			VALUES (:eid, :accnum, :edate, :loc, :country, :lat, :lon, :weather, :phase, :report, :pubdate, 
					(SELECT AirportId FROM Airport WHERE AirportCode = :airportcode), 
					(SELECT AircraftId FROM Aircraft WHERE RegistrationNumber = :registration))
		"""), {
			'eid': row.EventId, 
			'accnum': row.AccidentNumber, 
			'edate': row.EventDate, 
			'loc': row.Location, 
			'country': row.Country, 
			'lat': row.Latitude, 
			'lon': row.Longitude, 
			'weather': row.WeatherCondition, 
			'phase': row.PhaseOfFlight, 
			'report': row.ReportStatus, 
			'pubdate': row.PublicationDate, 
			'airportcode': row.AirportCode, 
			'registration': row.RegistrationNumber
		})

	# Insertion table Flight
	for row in flight_df_sql.itertuples():
		co.execute(text("""
			INSERT INTO Flight (EventId, PurposeOfFlight, FARDescription, Schedule, AirCarrier)
			VALUES (:eid, :pof, :far, :sched, :ac)
		"""), {
			'eid': row.EventId, 
			'pof': row.PurposeOfFlight, 
			'far': row.FARDescription, 
			'sched': row.Schedule, 
			'ac': row.AirCarrier
		})

	# Insertion table Injuries
	for row in injuries_df_sql.itertuples():
		co.execute(text("""
			INSERT INTO Injuries (EventId, InjurySeverity, FatalInjuries, SeriousInjuries, MinorInjuries, Uninjured)
			VALUES (:eid, :injseverity, :fatal, :serious, :minor, :uninjured)
		"""), {
			'eid': row.EventId, 
			'injseverity': row.InjurySeverity, 
			'fatal': row.FatalInjuries, 
			'serious': row.SeriousInjuries, 
			'minor': row.MinorInjuries, 
			'uninjured': row.Uninjured
		})

except exc.SQLAlchemyError as e:
    print("Erreur SQLAlchemy:", e)
finally:
    if co:
        co.close()
