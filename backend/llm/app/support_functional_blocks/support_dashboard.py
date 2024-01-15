
from sqlalchemy import create_engine, Column, String, func, extract,cast, TIMESTAMP, not_
from dateutil import parser
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm import declarative_base
from datetime import datetime, timedelta


Base=declarative_base()


class Issue(Base):
    __tablename__ = 'cfg_issue_master'
    issue_id = Column(String, primary_key=True, name='issue_id')
    issue_number = Column(String, name='issue_number')
    issue_title = Column(String, name='issue_title')
    issue_url = Column(String, name='issue_url')
    user_id = Column(String, name='user_id')
    user_name = Column(String, name='user_name')
    state = Column(String, name='state')
    assignee = Column(String, name='assignee')
    created_at = Column(String, name='created_at')
    updated_at = Column(String, name='updated_at')
    closed_at = Column(String, name='closed_at')
    issue_type = Column(String, name='issue_type')
    closed_month = Column(String, name='closed_month')

# "postgresql://postgres:pass@13.233.7.133:5432/githubissuedata"

# 'postgresql://postgres:Test123@localhost', 'statedb'
class SupportDashboard:
    def __init__(self):
        db_url= "postgresql://postgres:pass@localhost/statedb"
        # db_url= "postgresql://postgres:pass@localhost:5432/githubissuedata"
        self.engine = create_engine(db_url)
        Base.metadata.create_all(self.engine)
        Session = sessionmaker(bind=self.engine)
        self.session = Session()

    def dashboard_data(self):
        """
        Retrieves and aggregates data for generating a dashboard related to ticket issues.

        Returns:
            dict: A dictionary containing various statistics and distributions for the dashboard.

        Example:
            dashboard_data()

        Raises:
            Exception: If an error occurs during data retrieval.

        Notes:
            This function retrieves data related to ticket issues, including total counts, distribution by state, assignee,
            and issue type, and calculates various metrics such as turnaround time. The result is formatted as a dictionary
            for visualization on a dashboard.
        """
        try:
            total_count = self.session.query(func.count(Issue.issue_id)).scalar()
            created_count = self.session.query(func.count(Issue.issue_id)).filter(Issue.created_at.isnot(None)).scalar()
            updated_count = self.session.query(func.count(Issue.issue_id)).filter(Issue.updated_at.isnot(None)).scalar()

            state_distribution = self.session.query(Issue.state, func.count(Issue.issue_id)).group_by(Issue.state).all()
            assignee_distribution = self.session.query(Issue.assignee, func.count(Issue.issue_id)).group_by(Issue.assignee).all()
            issue_type_distribution = self.session.query(Issue.issue_type, func.count(Issue.issue_id)).group_by(Issue.issue_type).all()

            filtered_data = self.session.query(Issue.issue_id, Issue.issue_number, Issue.issue_title,
                                               Issue.state, Issue.assignee, Issue.created_at,
                                               Issue.updated_at, Issue.closed_at,
                                               Issue.issue_type, Issue.closed_at).filter(Issue.state.in_(['open', 'closed']),
                                                                                           Issue.issue_type.in_(['Bug', ' Feature Request','not mentioned','Question','Doc'])).all()

            # Calculate turnaround time for issue resolution
            def calculate_turnaround_time(closed_at, created_at):
                if closed_at and created_at:
                    resolved_time = closed_at
                    created_time = created_at
                    # Assuming you want the difference in days
                    return (resolved_time - created_time).days
                else:
                    return None
            last_3_months_resolutions = self.session.query(Issue.closed_at, Issue.created_at).filter(
                Issue.closed_at.isnot(None),
                Issue.closed_at >= datetime.now() - timedelta(days=90)
            ).all()
            last_3_months_turnaround_time = [
                calculate_turnaround_time(resolution[0], resolution[1]) for resolution in last_3_months_resolutions
            ]
            last_3_months_avg_turnaround_time = sum(filter(None, last_3_months_turnaround_time)) / len(last_3_months_turnaround_time) if last_3_months_turnaround_time else None

            last_6_months_resolutions = self.session.query(Issue.closed_at, Issue.created_at).filter(
                Issue.closed_at.isnot(None),
                Issue.closed_at >= datetime.now() - timedelta(days=180)
            ).all()
            last_6_months_turnaround_time = [
                calculate_turnaround_time(resolution[0], resolution[1]) for resolution in last_6_months_resolutions
            ]
            last_6_months_avg_turnaround_time = sum(filter(None, last_6_months_turnaround_time)) / len(last_6_months_turnaround_time) if last_6_months_turnaround_time else None        
            all_resolutions = self.session.query(Issue.closed_at, Issue.created_at).filter(Issue.closed_at.isnot(None)).all()
            overall_turnaround_time = [
                calculate_turnaround_time(resolution[0], resolution[1]) for resolution in all_resolutions
            ]
            overall_avg_turnaround_time = sum(filter(None, overall_turnaround_time)) / len(overall_turnaround_time) if overall_turnaround_time else None

            last_30_days_resolutions = self.session.query(Issue.closed_at, Issue.created_at).filter(
                Issue.closed_at.isnot(None),
                Issue.closed_at >= datetime.now() - timedelta(days=30)
            ).all()
            last_30_days_turnaround_time = [
                calculate_turnaround_time(resolution[0], resolution[1]) for resolution in last_30_days_resolutions
            ]
            last_30_days_avg_turnaround_time = sum(filter(None, last_30_days_turnaround_time)) / len(last_30_days_turnaround_time) if last_30_days_turnaround_time else None

            last_7_days_resolutions = self.session.query(Issue.closed_at, Issue.created_at).filter(
                Issue.closed_at.isnot(None),
                Issue.closed_at >= datetime.now() - timedelta(days=7)
            ).all()
            last_7_days_turnaround_time = [
                calculate_turnaround_time(resolution[0], resolution[1]) for resolution in last_7_days_resolutions
            ]
            last_7_days_avg_turnaround_time = sum(filter(None, last_7_days_turnaround_time)) / len(last_7_days_turnaround_time) if last_7_days_turnaround_time else None

            created_issues_by_year = self.session.query(extract('year', Issue.created_at), func.count(Issue.issue_id)).group_by(extract('year', Issue.created_at)).all()
            closed_issues_by_year = self.session.query(extract('year', Issue.closed_at), func.count(Issue.issue_id)).filter(Issue.closed_at.isnot(None)).group_by(extract('year', Issue.closed_at)).all()
            open_issues_by_year = (self.session.query(extract('year', Issue.created_at).label('issue_year'),func.count(Issue.issue_id)).filter(Issue.state == 'open', Issue.created_at.isnot(None)).group_by('issue_year').order_by('issue_year').all())

            monthly_resolutions = self.session.query(extract('month', Issue.closed_at).label('closed_month'),func.avg(extract('epoch', Issue.closed_at - Issue.created_at) / 86400).label('avg_turnaround_time')).filter(Issue.closed_at.isnot(None)).group_by(extract('month', Issue.closed_at)).all()

            monthly_avg_turnaround_time = [{'month': row.closed_month, 'avg_turnaround_time': row.avg_turnaround_time} for row in monthly_resolutions]

            avg_turnaround_by_type = self.session.query(
                Issue.issue_type,
                func.avg(extract('epoch', Issue.closed_at - Issue.created_at) / 86400).label('avg_turnaround_time')
            ).filter(
                Issue.closed_at.isnot(None),
                Issue.issue_type.in_(['Bug', 'Feature Request', 'not mentioned', 'Question', 'Doc'])
            ).group_by(Issue.issue_type).all()

            avg_turnaround_by_type_result = [
                {'issue_type': row.issue_type, 'avg_turnaround_time': row.avg_turnaround_time}
                for row in avg_turnaround_by_type
            ]

            result = {
                'total_count': total_count,
                'created_count': created_count,
                'updated_count': updated_count,
                'created_issues_by_year': [{'year': row[0], 'count': row[1]} for row in created_issues_by_year],
                'open_issues_by_year': [{'year': row[0], 'count': row[1]} for row in open_issues_by_year],

                'closed_issues_by_year': [{'year': row[0], 'count': row[1]} for row in closed_issues_by_year],
                'state_distribution': [{'state': row[0], 'count': row[1]} for row in state_distribution],
                'assignee_distribution': [{'assignee': row[0], 'count': row[1]} for row in assignee_distribution],
                'issue_type_distribution': [{'issue_type': row[0], 'count': row[1]} for row in issue_type_distribution],
                'filtered_data': [
                    {
                        'issue_number': row.issue_number,
                        'issue_title': row.issue_title,
                        'assignee': row.assignee,
                        'created_at': row.created_at,
                        'updated_at': row.updated_at,
                        'closed_at': row.closed_at,
                    }
                    for row in filtered_data
                ],
                'turnaround_time': {
                    'overall_avg': overall_avg_turnaround_time,
                    'last_30_days_avg': last_30_days_avg_turnaround_time,
                    'last_7_days_avg': last_7_days_avg_turnaround_time,
                    'last_3_months_avg': last_3_months_avg_turnaround_time,
                    'last_6_months_avg': last_6_months_avg_turnaround_time,
                },
                'monthly_avg_turnaround_time': monthly_avg_turnaround_time,
                'avg_turnaround_by_type': avg_turnaround_by_type_result,

            }

            return result
        except Exception as e:
            self.session.rollback()
            return {'error': str(e)}
        finally:
            self.session.close()
