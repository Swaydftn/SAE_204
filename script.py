from sqlalchemy import create_engine, exc, text
import pandas as pd

engine = create_engine("postgresql://doledemaze:achanger@londres/dbdoledemaze")

try:
	co = engine.connect()

	df = pd.read_csv('~/BDD/semestre2/SAE204/archive/AviationData.csv', sep=',', encoding='latin1', low_memory=False)


	co.execute(text("DROP TABLE IF EXISTS Weather, Injuries, Flight, Event, Aircraft, Airport CASCADE;"))

	# Table Airport
	co.execute(text("""
		CREATE TABLE Airport (
			AirportCode VARCHAR(10) PRIMARY KEY,
			AirportName VARCHAR(255),
			Country VARCHAR(100),
			Latitude VARCHAR(100),
			Longitude VARCHAR(100)
		);
	"""))

	# Table Aircraft
	co.execute(text("""
		CREATE TABLE Aircraft (
			RegistrationNumber VARCHAR(50) PRIMARY KEY,
			Make VARCHAR(100),
			Model VARCHAR(100),
			AircraftDamage VARCHAR(50),
			AircraftCategory VARCHAR(50),
			AmateurBuilt BOOLEAN,
			NumberOfEngines INT,
			EngineType VARCHAR(100)
		);
	"""))

	# Table Flight
	co.execute(text("""
		CREATE TABLE Flight (
			FlightId SERIAL PRIMARY KEY,
			RegistrationNumber VARCHAR(50) REFERENCES Aircraft(RegistrationNumber),
			PurposeOfFlight VARCHAR(100),
			FARDescription VARCHAR(100),
			Schedule VARCHAR(50),
			AirCarrier VARCHAR(100),
			PhaseOfFlight VARCHAR(100)
		);
	"""))

	# Table Event
	co.execute(text("""
		CREATE TABLE Event (
			EventId VARCHAR(50) PRIMARY KEY,
			AccidentNumber VARCHAR(20),
			EventDate DATE,
			AirportCode VARCHAR(10) REFERENCES Airport(AirportCode),
			RegistrationNumber VARCHAR(50) REFERENCES Aircraft(RegistrationNumber),
			FlightId INT REFERENCES Flight(FlightId),
			ReportStatus TEXT,
			PublicationDate DATE
		);
	"""))

	# Table Injuries
	co.execute(text("""
		CREATE TABLE Injuries (
			EventId VARCHAR(50) PRIMARY KEY REFERENCES Event(EventId),
			FatalInjuries INT,
			SeriousInjuries INT,
			MinorInjuries INT,
			Uninjured INT,
			InjurySeverity VARCHAR(50)
		);
	"""))

	# Table Weather
	co.execute(text("""
		CREATE TABLE Weather (
			EventId VARCHAR(50) PRIMARY KEY REFERENCES Event(EventId),
			WeatherCondition VARCHAR(50)
		);
	"""))

	airport_df = df[['Airport.Code', 'Airport.Name', 'Country', 'Latitude', 'Longitude']].dropna().drop_duplicates(subset=['Airport.Code'])
	airport_df.columns = ['AirportCode', 'AirportName', 'Country', 'Latitude', 'Longitude']

	aircraft_df = df[['Registration.Number','Make','Model','Aircraft.damage','Aircraft.Category','Amateur.Built','Number.of.Engines','Engine.Type']].dropna().drop_duplicates(subset=['Registration.Number'])
	aircraft_df.columns = ['RegistrationNumber','Make','Model','AircraftDamage','AircraftCategory','AmateurBuilt','NumberOfEngines','EngineType']

	flight_df = df[['Registration.Number','Purpose.of.flight','FAR.Description','Schedule','Air.carrier','Broad.phase.of.flight']].dropna()
	flight_df.columns = ['RegistrationNumber','PurposeOfFlight','FARDescription','Schedule','AirCarrier','PhaseOfFlight']
	flight_df = flight_df[flight_df['RegistrationNumber'].isin(aircraft_df['RegistrationNumber'])].drop_duplicates()

	event_df = df[['Event.Id','Accident.Number','Event.Date','Airport.Code','Registration.Number','Report.Status','Publication.Date']].dropna().drop_duplicates(subset=['Event.Id'])
	event_df.columns = ['EventId','AccidentNumber','EventDate','AirportCode','RegistrationNumber','ReportStatus','PublicationDate']
	event_df = event_df[event_df['AirportCode'].isin(airport_df['AirportCode'])]
	event_df = event_df[event_df['RegistrationNumber'].isin(aircraft_df['RegistrationNumber'])]


	injuries_df = df[['Event.Id','Total.Fatal.Injuries','Total.Serious.Injuries','Total.Minor.Injuries','Total.Uninjured','Injury.Severity']].dropna()
	injuries_df.columns = ['EventId','FatalInjuries','SeriousInjuries','MinorInjuries','Uninjured','InjurySeverity']
	injuries_df = injuries_df[injuries_df['EventId'].isin(event_df['EventId'])].drop_duplicates(subset=['EventId'])

	weather_df = df[['Event.Id','Weather.Condition']].dropna()
	weather_df.columns = ['EventId','WeatherCondition']
	weather_df = weather_df[weather_df['EventId'].isin(event_df['EventId'])].drop_duplicates(subset=['EventId'])

	# Remplasser les NaN par NULL
	airport_df_sql = airport_df.fillna('NULL')
	aircraft_df_sql = aircraft_df.fillna('NULL')
	flight_df_sql = flight_df.fillna('NULL')
	event_df_sql = event_df.fillna('NULL')
	injuries_df_sql = injuries_df.fillna('NULL')
	weather_df_sql = weather_df.fillna('NULL')



	# Airport
	for row in airport_df_sql.itertuples():
		co.execute(text("""
			INSERT INTO Airport (AirportCode, AirportName, Country, Latitude, Longitude)
			VALUES (:code, :name, :country, :lat, :lon)
		"""), {
			'code': row.AirportCode,
			'name': row.AirportName,
			'country': row.Country,
			'lat': row.Latitude,
			'lon': row.Longitude
		})

	# Aircraft
	for row in aircraft_df_sql.itertuples():
		co.execute(text("""
			INSERT INTO Aircraft (RegistrationNumber, Make, Model, AircraftDamage, AircraftCategory, AmateurBuilt, NumberOfEngines, EngineType)
			VALUES (:reg, :make, :model, :damage, :category, :ab, :noe, :etype)
		"""), {
			'reg': row.RegistrationNumber,
			'make': row.Make,
			'model': row.Model,
			'damage': row.AircraftDamage,
			'category': row.AircraftCategory,
			'ab': row.AmateurBuilt,
			'noe': row.NumberOfEngines,
			'etype': row.EngineType
		})

	# Flight
	flight_id_map = {}
	for row in flight_df_sql.itertuples():
		result = co.execute(text("""
			INSERT INTO Flight (RegistrationNumber, PurposeOfFlight, FARDescription, Schedule, AirCarrier, PhaseOfFlight)
			VALUES (:reg, :purpose, :far, :sched, :carrier, :phase)
			RETURNING FlightId
		"""), {
			'reg': row.RegistrationNumber,
			'purpose': row.PurposeOfFlight,
			'far': row.FARDescription,
			'sched': row.Schedule,
			'carrier': row.AirCarrier,
			'phase': row.PhaseOfFlight
		})
		flight_id = result.scalar()
		flight_id_map[row.RegistrationNumber] = flight_id

	# Event
	for row in event_df_sql.itertuples():
		flight_id = flight_id_map.get(row.RegistrationNumber, None)
		co.execute(text("""
			INSERT INTO Event (EventId, AccidentNumber, EventDate, AirportCode, RegistrationNumber, FlightId, ReportStatus, PublicationDate)
			VALUES (:eid, :accnum, :edate, :airportcode, :reg, :fid, :report, :pubdate)
		"""), {
			'eid': row.EventId,
			'accnum': row.AccidentNumber,
			'edate': row.EventDate,
			'airportcode': row.AirportCode,
			'reg': row.RegistrationNumber,
			'fid': flight_id,
			'report': row.ReportStatus,
			'pubdate': row.PublicationDate
		})

	# Injuries
	for row in injuries_df_sql.itertuples():
		co.execute(text("""
			INSERT INTO Injuries (EventId, FatalInjuries, SeriousInjuries, MinorInjuries, Uninjured, InjurySeverity)
			VALUES (:eid, :fatal, :serious, :minor, :uninjured, :severity)
		"""), {
			'eid': row.EventId,
			'fatal': row.FatalInjuries,
			'serious': row.SeriousInjuries,
			'minor': row.MinorInjuries,
			'uninjured': row.Uninjured,
			'severity': row.InjurySeverity
		})

	# Weather
	for row in weather_df_sql.itertuples():
		co.execute(text("""
			INSERT INTO Weather (EventId, WeatherCondition)
			VALUES (:eid, :condition)
		"""), {
			'eid': row.EventId,
			'condition': row.WeatherCondition
		})


except exc.SQLAlchemyError as e:
    print("Erreur SQLAlchemy:", e)
finally:
    if co:
        co.close()
